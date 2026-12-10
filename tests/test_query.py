from kortan.search import fts_query, make_snippet, query_terms


def test_stopwords_are_dropped():
    assert query_terms("Wann kann ich das Büro kündigen?") == ["Büro", "kündigen"]
    assert query_terms("das ist") == ["das", "ist"]  # nur Füllwörter: trotzdem suchen


def test_fts_query_is_safe():
    assert fts_query(['A"B', "c"], all_terms=True) == '"AB"* AND "c"*'


def test_snippet_matches_word_start_only():
    text = "monatlich zahlbar. " * 30 + "Hier steht ich am Ende."
    snippet = make_snippet(text, ["ich"])
    assert "ich am Ende" in snippet
