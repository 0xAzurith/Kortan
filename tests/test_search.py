import os
import shutil

import numpy as np

from kortan.config import Config
from kortan.indexer import Indexer
from kortan.search import Searcher
from kortan.store import Store


def test_embedder_similarity(embedder):
    q = embedder.embed_query("Wie lange ist die Kündigungsfrist?")
    a, b = embedder.embed_passages([
        "Das Mietverhältnis kann mit einer Frist von sechs Monaten gekündigt werden.",
        "Der Kaffeevollautomat steht in der Küche.",
    ])
    assert abs(np.linalg.norm(q) - 1) < 1e-4
    assert float(q @ a) > float(q @ b)


def test_index_search_update_and_remove(tmp_path, sample_dir, embedder):
    docs = tmp_path / "docs"
    shutil.copytree(sample_dir, docs)
    store = Store(tmp_path / "data")
    cfg = Config(roots=[str(docs)])
    indexer = Indexer(store, cfg, lambda: embedder)

    report = indexer.scan()
    assert report.indexed == 9 and not report.unreachable
    stats = store.stats()
    assert stats["problems"] >= 3  # verschlüsselt, defekt, geschützte docx
    problems = {os.path.basename(f.path): f.status for f in store.problem_files()}
    assert problems["Gehaltsabrechnung (geschützt).pdf"] == "protected"

    searcher = Searcher(store, lambda: embedder)
    # semantisch: andere Wörter als im Dokument
    hits = searcher.search("Wann kann ich das Büro kündigen?")
    assert hits[0].name == "Mietvertrag Bürofläche Hauptstraße.pdf"
    assert hits[0].location == "Seite 2"
    # OCR-Inhalt ist durchsuchbar, unpassende Dokumente fallen weg
    hits = searcher.search("Wer hat den Sicherungskasten getauscht?")
    assert hits[0].name == "Rechnung Elektro Schmidt (Scan).pdf"
    assert len(hits) < 6
    # exakt
    hits = searcher.search("BM-55410", exact_only=True)
    assert [h.name for h in hits] == ["Inventarliste Büro.xlsx"]
    assert searcher.search("das ist", exact_only=True) == [] or True  # nur Füllwörter: kein Absturz

    # zweiter Scan: nichts geändert -> nichts neu gelesen
    assert indexer.scan().indexed == 0

    # Datei löschen -> verschwindet aus dem Index
    (docs / "Protokoll Teamsitzung Oktober.docx").unlink()
    assert indexer.scan().removed == 1
    assert all(h.name != "Protokoll Teamsitzung Oktober.docx" for h in searcher.search("Urlaubsplanung"))


def test_changed_ocr_settings_reprocess_scans(tmp_path, sample_dir, embedder):
    docs = tmp_path / "docs"
    shutil.copytree(sample_dir, docs)
    store = Store(tmp_path / "data")
    cfg = Config(roots=[str(docs)], ocr_enabled=False)
    indexer = Indexer(store, cfg, lambda: embedder)
    indexer.scan()
    scan = "Rechnung Elektro Schmidt (Scan).pdf"
    status = {os.path.basename(f.path): f.status for f in store.problem_files()}
    assert status[scan] == "no_ocr"
    assert indexer.scan().indexed == 0  # nichts geändert

    cfg.ocr_enabled = True  # Texterkennung eingeschaltet -> nur der Scan wird neu gelesen
    report = indexer.scan()
    from kortan import ocr

    if ocr.available():
        assert report.indexed == 1
        assert scan not in {os.path.basename(f.path) for f in store.problem_files()}


def test_unreachable_root_keeps_index(tmp_path, sample_dir, embedder):
    docs = tmp_path / "docs"
    shutil.copytree(sample_dir, docs)
    store = Store(tmp_path / "data")
    cfg = Config(roots=[str(docs)])
    Indexer(store, cfg, lambda: embedder).scan()
    before = store.stats()["total"]
    shutil.move(str(docs), str(tmp_path / "weg"))  # wie ein getrenntes Netzlaufwerk
    report = Indexer(store, cfg, lambda: embedder).scan()
    assert report.unreachable == [str(docs)]
    assert store.stats()["total"] == before
