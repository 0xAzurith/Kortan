"""Datenhaltung im Datenordner.

* ``kortan.db`` (SQLite): Dateiliste mit Status, Änderungsdatum und eine
  Volltext-Tabelle (FTS5) für exakte Worttreffer.
* ``vectors/`` (LanceDB): die Text-Abschnitte mit ihren Embedding-Vektoren
  für die inhaltliche (semantische) Suche.
"""
from __future__ import annotations

import logging
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import numpy as np
import pyarrow as pa

from kortan import paths
from kortan.paths import path_key
from kortan.embedder import DIM

log = logging.getLogger(__name__)

SCHEMA_VERSION = 1
TABLE = "chunks"


@dataclass
class FileRow:
    id: int
    path: str
    size: int
    mtime: float
    status: str
    message: str
    chunks: int


@dataclass
class Chunk:
    chunk_no: int
    location: str
    text: str


class Store:
    def __init__(self, base: Path | None = None):
        self.base = base or paths.data_dir()
        self.base.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base / "kortan.db"
        self._local = threading.local()
        self._write_lock = threading.Lock()
        self._init_sqlite()
        self._init_lance()

    # ------------------------------------------------------------ SQLite
    @property
    def conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA foreign_keys=ON")
            self._local.conn = conn
        return conn

    def _init_sqlite(self) -> None:
        c = self.conn
        # Windows unterscheidet bei Pfaden keine Groß-/Kleinschreibung, Linux schon
        collate = "COLLATE NOCASE" if paths.IS_WINDOWS else ""
        c.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                path TEXT NOT NULL UNIQUE {collate},
                root TEXT NOT NULL,
                size INTEGER NOT NULL,
                mtime REAL NOT NULL,
                status TEXT NOT NULL,
                message TEXT NOT NULL DEFAULT '',
                chunks INTEGER NOT NULL DEFAULT 0,
                indexed_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS files_root ON files(root);
            CREATE INDEX IF NOT EXISTS files_status ON files(status);
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                text, file_id UNINDEXED, chunk_no UNINDEXED, location UNINDEXED,
                tokenize = 'unicode61 remove_diacritics 2'
            );
            """
        )
        c.execute("INSERT OR IGNORE INTO meta VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
        c.commit()

    # ------------------------------------------------------------ LanceDB
    def _init_lance(self) -> None:
        import lancedb

        self.lance = lancedb.connect(str(self.base / "vectors"), read_consistency_interval=timedelta(0))
        schema = pa.schema(
            [
                ("file_id", pa.int64()),
                ("chunk_no", pa.int32()),
                ("location", pa.string()),
                ("text", pa.string()),
                ("vector", pa.list_(pa.float32(), DIM)),
            ]
        )
        try:
            self.table = self.lance.open_table(TABLE)
        except Exception:  # noqa: BLE001 - Tabelle existiert noch nicht
            self.table = self.lance.create_table(TABLE, schema=schema)

    # ------------------------------------------------------------ Meta
    def get_meta(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def set_meta(self, key: str, value: str) -> None:
        with self._write_lock:
            self.conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))
            self.conn.commit()

    # ------------------------------------------------------------ Lesen
    def files_under(self, root: str) -> dict[str, FileRow]:
        rows = self.conn.execute(
            "SELECT id, path, size, mtime, status, message, chunks FROM files WHERE root = ?", (root,)
        ).fetchall()
        return {path_key(r[1]): FileRow(*r) for r in rows}

    def roots(self) -> list[str]:
        return [r[0] for r in self.conn.execute("SELECT DISTINCT root FROM files")]

    def get_files(self, ids: list[int]) -> dict[int, FileRow]:
        if not ids:
            return {}
        marks = ",".join("?" * len(ids))
        rows = self.conn.execute(
            f"SELECT id, path, size, mtime, status, message, chunks FROM files WHERE id IN ({marks})", ids
        ).fetchall()
        return {r[0]: FileRow(*r) for r in rows}

    def problem_files(self) -> list[FileRow]:
        rows = self.conn.execute(
            "SELECT id, path, size, mtime, status, message, chunks FROM files "
            "WHERE status NOT IN ('ok', 'ok_ocr') ORDER BY status, path"
        ).fetchall()
        return [FileRow(*r) for r in rows]

    def stats(self) -> dict[str, int]:
        out = {"total": 0, "searchable": 0, "problems": 0}
        for status, count in self.conn.execute("SELECT status, COUNT(*) FROM files GROUP BY status"):
            out["total"] += count
            if status in ("ok", "ok_ocr"):
                out["searchable"] += count
            else:
                out["problems"] += count
        return out

    # ------------------------------------------------------------ Schreiben
    def save_file(self, path: str, root: str, size: int, mtime: float, status: str, message: str,
                  chunks: list[Chunk], vectors: np.ndarray | None) -> None:
        """Legt eine Datei an oder ersetzt sie komplett (alte Abschnitte weg)."""
        with self._write_lock:
            c = self.conn
            row = c.execute("SELECT id FROM files WHERE path = ?", (path,)).fetchone()
            if row:
                file_id = row[0]
                self._delete_chunks([file_id])
                c.execute(
                    "UPDATE files SET path=?, root=?, size=?, mtime=?, status=?, message=?, chunks=?, indexed_at=? WHERE id=?",
                    (path, root, size, mtime, status, message, len(chunks), time.time(), file_id),
                )
            else:
                cur = c.execute(
                    "INSERT INTO files (path, root, size, mtime, status, message, chunks, indexed_at) VALUES (?,?,?,?,?,?,?,?)",
                    (path, root, size, mtime, status, message, len(chunks), time.time()),
                )
                file_id = cur.lastrowid
            if chunks:
                c.executemany(
                    "INSERT INTO chunks_fts (text, file_id, chunk_no, location) VALUES (?,?,?,?)",
                    [(ch.text, file_id, ch.chunk_no, ch.location) for ch in chunks],
                )
            c.commit()
            if chunks and vectors is not None:
                self.table.add(
                    pa.table(
                        {
                            "file_id": pa.array([file_id] * len(chunks), pa.int64()),
                            "chunk_no": pa.array([ch.chunk_no for ch in chunks], pa.int32()),
                            "location": [ch.location for ch in chunks],
                            "text": [ch.text for ch in chunks],
                            "vector": pa.FixedSizeListArray.from_arrays(
                                pa.array(vectors.reshape(-1), pa.float32()), DIM
                            ),
                        }
                    )
                )

    def _delete_chunks(self, file_ids: list[int]) -> None:
        for i in range(0, len(file_ids), 500):
            part = file_ids[i:i + 500]
            marks = ",".join("?" * len(part))
            self.conn.execute(f"DELETE FROM chunks_fts WHERE file_id IN ({marks})", part)
            self.table.delete(f"file_id IN ({','.join(str(int(x)) for x in part)})")

    def remove_files(self, file_ids: list[int]) -> None:
        if not file_ids:
            return
        with self._write_lock:
            self._delete_chunks(file_ids)
            for i in range(0, len(file_ids), 500):
                part = file_ids[i:i + 500]
                self.conn.execute(f"DELETE FROM files WHERE id IN ({','.join('?' * len(part))})", part)
            self.conn.commit()

    def remove_root(self, root: str) -> None:
        ids = [r[0] for r in self.conn.execute("SELECT id FROM files WHERE root = ?", (root,))]
        self.remove_files(ids)

    def optimize(self) -> None:
        """Räumt alte LanceDB-Versionen auf, damit der Index nicht wächst."""
        try:
            # eine Minute Puffer, damit eine parallel laufende Suche nie eine
            # gerade gelöschte Version liest
            self.table.optimize(cleanup_older_than=timedelta(minutes=1))
        except Exception:  # noqa: BLE001
            log.warning("LanceDB-Optimierung fehlgeschlagen", exc_info=True)
        try:
            with self._write_lock:
                self.conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES ('optimize')")
                self.conn.commit()
        except sqlite3.Error:
            log.warning("FTS-Optimierung fehlgeschlagen", exc_info=True)

    # ------------------------------------------------------------ Suche
    def vector_search(self, vector: np.ndarray, limit: int) -> list[dict]:
        if self.table.count_rows() == 0:
            return []
        return (
            self.table.search(vector.tolist())
            .metric("cosine")
            .select(["file_id", "chunk_no", "location", "text", "_distance"])
            .limit(limit)
            .to_list()
        )

    def keyword_search(self, fts_query: str, limit: int) -> list[tuple]:
        try:
            return self.conn.execute(
                "SELECT file_id, chunk_no, location, text FROM chunks_fts WHERE chunks_fts MATCH ? "
                "ORDER BY bm25(chunks_fts) LIMIT ?",
                (fts_query, limit),
            ).fetchall()
        except sqlite3.OperationalError:
            log.debug("Ungültige FTS-Anfrage: %s", fts_query, exc_info=True)
            return []
