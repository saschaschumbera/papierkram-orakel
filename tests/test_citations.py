"""Belegprüfung: Zitate des Modells werden im gesendeten Kontext gesucht, nicht geglaubt."""

from core.citations import locate, split_quotes, verify
from core.store import SearchResult

MANUAL = [
    SearchResult(1, "bosch_wat28.pdf", "S. 3", "Kapitel 4: Programme\n\nProgramm 4 (Wolle) wäscht bei 30 °C.", 0.0),
    SearchResult(
        2,
        "bosch_wat28.pdf",
        "S. 12",
        "Entkalken Sie das Gerät alle zwei Monate. Halten Sie dazu die Taste „Pflege“ drei Sekun-\nden gedrückt.",
        0.0,
    ),
    SearchResult(3, "mietvertrag.pdf", "S. 2", "Die Kaution beträgt drei Monatsmieten.", 0.0),
]


def test_split_quotes_separates_answer_and_block():
    text = 'Alle zwei Monate entkalken [1].\n\nZITATE:\n[1] "Entkalken Sie das Gerät alle zwei Monate."\n'
    body, quotes = split_quotes(text)
    assert body == "Alle zwei Monate entkalken [1]."
    assert quotes == {1: "Entkalken Sie das Gerät alle zwei Monate."}


def test_split_quotes_without_block_keeps_text():
    assert split_quotes("Dazu steht nichts in den Unterlagen.") == ("Dazu steht nichts in den Unterlagen.", {})


def test_verified_quote_gets_page_from_where_it_was_found():
    text = (
        "Programm 4 nehmen [1]. Kaution: drei Mieten [2].\nZITATE:\n"
        '[1] "Programm 4 (Wolle)"\n[2] "Die Kaution beträgt drei Monatsmieten."'
    )
    body, cites = verify(text, MANUAL)
    assert body == "Programm 4 nehmen [1]. Kaution: drei Mieten [2]."
    assert [(c.ref, c.verified, c.source, c.location) for c in cites] == [
        (1, True, "bosch_wat28.pdf", "S. 3"),
        (2, True, "mietvertrag.pdf", "S. 2"),
    ]


def test_invented_quote_is_not_verified():
    _, cites = verify('Jährlich entkalken [1].\nZITATE:\n[1] "Entkalken Sie das Gerät einmal im Jahr."', MANUAL)
    assert len(cites) == 1
    assert not cites[0].verified
    assert cites[0].source == ""


def test_typography_hyphenation_and_ellipsis_are_tolerated():
    # Andere Anführungszeichen, Trennung am Zeilenende im PDF, Auslassung mit "..."
    quote = 'Entkalken Sie das Gerät ... Halten Sie dazu die Taste "Pflege" drei Sekunden gedrückt.'
    hit = locate(quote, MANUAL)
    assert hit is not None and hit.location == "S. 12"


def test_ellipsis_parts_must_appear_in_order():
    assert locate("drei Sekunden gedrückt ... Entkalken Sie das Gerät", MANUAL) is None


def test_quote_across_chunk_boundary_of_same_file():
    chunks = [
        SearchResult(1, "a.pdf", "S. 1", "Der Motor hat zehn Jahre", 0.0),
        SearchResult(2, "a.pdf", "S. 1", "Garantie ab Kaufdatum.", 0.0),
    ]
    hit = locate("zehn Jahre Garantie ab Kaufdatum", chunks)
    assert hit is not None and hit.id == 1


def test_too_short_quote_does_not_count():
    _, cites = verify('Ja [1].\nZITATE:\n[1] "drei"', MANUAL)
    assert not cites[0].verified


def test_hyphenated_compound_at_line_end_matches_with_hyphen():
    chunks = [SearchResult(1, "g.md", "Garantie", "deckt Hardware-\nDefekte durch Materialfehler ab", 0.0)]
    assert locate("deckt Hardware-Defekte durch Materialfehler ab", chunks) is not None


def test_quoted_fragments_around_ellipsis():
    chunks = [SearchResult(1, "beleg.pdf", "S. 1 (OCR)", "Artikel: ThinkPad X1\nSeriennummer: PF-77213X-DE", 0.0)]
    assert locate('Artikel: ThinkPad X1" ... "Seriennummer: PF-77213X-DE', chunks) is not None


def test_heading_shown_to_the_model_counts_as_document_text():
    chunks = [SearchResult(1, "katalog.md", "Ersatzteilkatalog (fiktiv)", "Dieser Katalog listet Teile.", 0.0)]
    assert locate("Ersatzteilkatalog (fiktiv)", chunks) is not None


def test_reworded_quote_stays_unverified():
    chunks = [
        SearchResult(
            1, "v.md", "§8", "Eine ordentliche Kündigung vor Ablauf der Mindestlaufzeit ist ausgeschlossen.", 0.0
        )
    ]
    assert (
        locate("Eine ordentliche Kündigung vor Ablauf der Mindestvertragslaufzeit ist ausgeschlossen.", chunks) is None
    )


def test_source_note_after_closing_quote_is_ignored():
    text = 'Drei Mieten [1].\nZITATE:\n[1] "Die Kaution beträgt drei Monatsmieten." (mietvertrag.pdf, §6)'
    _, cites = verify(text, MANUAL)
    assert cites[0].quote == "Die Kaution beträgt drei Monatsmieten."
    assert cites[0].verified
