"""Lokales Embedding-Modell (multilingual-e5-small, ONNX, int8).

Läuft auf der CPU über ONNX Runtime, ohne Internet. Nutzt höchstens die Hälfte
der Prozessorkerne, damit der Rechner beim Scannen bedienbar bleibt.
"""
from __future__ import annotations

import os
import threading

import numpy as np

from kortan import paths

DIM = 384
MAX_TOKENS = 512


class Embedder:
    def __init__(self, model_dir=None, threads: int | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        try:
            ort.disable_telemetry_events()  # keine Diagnose-Ereignisse an Windows melden
        except AttributeError:
            pass
        model_dir = model_dir or paths.model_dir()
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(MAX_TOKENS)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads or max(1, (os.cpu_count() or 2) // 2)
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        # Ohne Speicher-Arena: gleiche Geschwindigkeit, ~250 MB weniger RAM
        options.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(
            str(model_dir / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.input_names = {i.name for i in self.session.get_inputs()}
        self._lock = threading.Lock()

    def _embed(self, texts: list[str]) -> np.ndarray:
        encodings = self.tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in encodings], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.input_names:
            feed["token_type_ids"] = np.zeros_like(ids)
        with self._lock:
            hidden = self.session.run(None, feed)[0]
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.clip(norms, 1e-12, None)).astype(np.float32)

    def embed_passages(self, texts: list[str], batch_size: int = 16) -> np.ndarray:
        out = [self._embed(["passage: " + t for t in texts[i:i + batch_size]])
               for i in range(0, len(texts), batch_size)]
        return np.vstack(out) if out else np.zeros((0, DIM), dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed(["query: " + text])[0]


_shared: Embedder | None = None
_shared_lock = threading.Lock()


def shared() -> Embedder:
    """Ein gemeinsames Modell für Suche und Scan (spart ~200 MB RAM)."""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = Embedder()
        return _shared
