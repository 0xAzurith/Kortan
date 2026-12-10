"""Hybride Suche: Bedeutung (Vektoren) + exakte Wörter (Volltext).

Beide Trefferlisten werden per Reciprocal Rank Fusion zusammengeführt und je
Datei auf den besten Abschnitt verdichtet.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from kortan.store import Store

RRF_K = 60
OR_WEIGHT = 0.5  # Treffer, die nur einen Teil der Wörter enthalten, zählen weniger
# Vektor-Treffer, die deutlich schwächer sind als der beste, werden ausgeblendet
SIMILARITY_GAP = 0.06
_word = re.compile(r"[\w\-]+", re.UNICODE)

STOPWORDS = set(
    """
    der die das den dem des ein eine einer eines einem einen und oder aber auch als am an auf aus bei bis
    da dass du er es ich ihr im in ist kann können muss mit nach nicht noch nur ob sie so um uns von vom
    vor war was wie wir wo wann warum welche welcher welches wird werden zu zum zur über unter sich sind
    hat habe haben mein meine dein deine wer gibt gab man mal bitte
    the a an and or of to in is are for on with what where when how which who
    """.split()
)


@dataclass
class Hit:
    file_id: int
    path: str
    name: str
    folder: str
    location: str
    snippet: str
    score: float
    similarity: float | None  # 0..1, nur bei inhaltlichem Treffer
    keyword: bool  # enthält die Suchwörter wörtlich
    terms: list[str]


def query_terms(query: str) -> list[str]:
    words = [t for t in _word.findall(query) if len(t) > 1]
    content = [t for t in words if t.lower() not in STOPWORDS]
    return content or words


def fts_query(terms: list[str], all_terms: bool) -> str:
    quoted = ['"' + t.replace('"', "") + '"*' for t in terms]
    return (" AND " if all_terms else " OR ").join(quoted)


def make_snippet(text: str, terms: list[str], width: int = 320) -> str:
    text = " ".join(text.split())
    positions = []
    for t in terms:
        m = re.search(r"(?<!\w)" + re.escape(t), text, re.IGNORECASE)
        if m:
            positions.append(m.start())
    if not positions:
        return text[:width] + ("…" if len(text) > width else "")
    start = max(0, min(positions) - width // 4)
    if start > 0:
        space = text.find(" ", start)
        start = space + 1 if 0 <= space < start + 30 else start
    end = min(len(text), start + width)
    return ("…" if start > 0 else "") + text[start:end] + ("…" if end < len(text) else "")


class Searcher:
    def __init__(self, store: Store, embedder_factory):
        self.store = store
        self._embedder_factory = embedder_factory

    def search(self, query: str, limit: int = 30, exact_only: bool = False) -> list[Hit]:
        query = query.strip()
        if not query:
            return []
        terms = query_terms(query)
        fused: dict[tuple[int, int], dict] = {}

        def add(file_id, chunk_no, location, text, rank, similarity=None, keyword=False, weight=1.0):
            key = (int(file_id), int(chunk_no))
            item = fused.setdefault(key, {"location": location, "text": text, "score": 0.0,
                                          "similarity": None, "keyword": False})
            item["score"] += weight / (RRF_K + rank)
            if similarity is not None:
                item["similarity"] = similarity
            item["keyword"] = item["keyword"] or keyword

        if terms:
            rows = self.store.keyword_search(fts_query(terms, all_terms=True), 80)
            for rank, (file_id, chunk_no, location, text) in enumerate(rows):
                add(file_id, chunk_no, location, text, rank, keyword=True)
            if len(terms) > 1 and not exact_only:
                partial = self.store.keyword_search(fts_query(terms, all_terms=False), 80)
                for rank, (file_id, chunk_no, location, text) in enumerate(partial):
                    add(file_id, chunk_no, location, text, rank, weight=OR_WEIGHT)

        if not exact_only:
            vector = self._embedder_factory().embed_query(query)
            rows = self.store.vector_search(vector, 80)
            best_sim = max((1.0 - float(r["_distance"]) for r in rows), default=0.0)
            for rank, row in enumerate(rows):
                similarity = max(0.0, 1.0 - float(row["_distance"]))
                if similarity < best_sim - SIMILARITY_GAP and (int(row["file_id"]), int(row["chunk_no"])) not in fused:
                    continue  # schwacher Treffer ohne Wortübereinstimmung
                add(row["file_id"], row["chunk_no"], row["location"], row["text"], rank, similarity)

        # je Datei: Punktzahl = beste Stelle; Vorschau = exakter Treffer,
        # sonst die inhaltlich ähnlichste Stelle
        def snippet_rank(item):
            return (item["keyword"], item["similarity"] or 0.0, item["score"])

        best: dict[int, dict] = {}
        file_score: dict[int, float] = {}
        counts: dict[int, int] = {}
        for (file_id, _), item in fused.items():
            counts[file_id] = counts.get(file_id, 0) + 1
            file_score[file_id] = max(file_score.get(file_id, 0.0), item["score"])
            if file_id not in best or snippet_rank(item) > snippet_rank(best[file_id]):
                best[file_id] = item

        files = self.store.get_files(list(best))
        hits: list[Hit] = []
        for file_id, item in best.items():
            row = files.get(file_id)
            if row is None:
                continue
            bonus = min(counts[file_id] - 1, 4) * 0.002  # mehrere passende Stellen
            hits.append(
                Hit(
                    file_id=file_id,
                    path=row.path,
                    name=os.path.basename(row.path),
                    folder=os.path.dirname(row.path),
                    location=item["location"],
                    snippet=make_snippet(item["text"], terms),
                    score=file_score[file_id] + bonus,
                    similarity=item["similarity"],
                    keyword=item["keyword"],
                    terms=terms,
                )
            )
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]
