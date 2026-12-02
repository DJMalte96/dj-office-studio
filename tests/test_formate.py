"""Seit 1.19.2: gemeinsame Schreibweisen (formate.py)."""


def test_formate(app_modul):
    import formate
    assert formate.datum("2026-11-30") == "30.11.2026" and formate.datum("2026-11-30T10:00:00") == "30.11.2026"
    assert formate.datum("") == formate.datum(None) == formate.datum("30.11.2026") == formate.datum("2026-1-5") == ""
    assert formate.euro(1234.5) == "1.234,50 €" and formate.euro(None) == "0,00 €" and formate.euro(-12) == "-12,00 €"
    assert formate.komma(1234.5) == "1234,50" and formate.komma(None) == ""
