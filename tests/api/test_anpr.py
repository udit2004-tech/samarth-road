"""ANPR candidate extraction tests (no OCR model loading)."""

from app.ai_engine.anpr import extract_candidates, normalize_plate_text


def test_normalize_plate_text():
    assert normalize_plate_text("up-25 ab 1234") == "UP25AB1234"


def test_extract_candidates_valid_plate_first():
    results = [
        (None, "UP25AB1234", 0.92),
        (None, "IND", 0.6),
    ]
    candidates = extract_candidates(results)
    assert candidates[0]["plate"] == "UP25AB1234"
    assert candidates[0]["format_valid"] is True


def test_correct_plate_fixes_digit_confusions():
    from app.ai_engine.anpr import correct_plate

    corrected, changes = correct_plate("UPZSAB1234")
    assert corrected == "UP25AB1234"
    assert changes == 2
