"""ANPR plate-text extraction with EasyOCR and format-aware correction."""

import re

PLATE_PATTERN = re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4}$")

LETTER_TO_DIGIT = {
    "O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2",
    "S": "5", "G": "6", "T": "7", "B": "8", "A": "4",
}
DIGIT_TO_LETTER = {
    "0": "O", "1": "I", "2": "Z", "4": "A", "5": "S", "6": "G",
    "7": "T", "8": "B",
}

_reader = None


def get_reader():
    """Load the OCR reader once, lazily."""
    global _reader
    if _reader is None:
        import easyocr

        _reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _reader


def normalize_plate_text(text):
    """Keep only letters and digits, uppercase."""
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def _convert(segment, mapping, want_digit):
    converted = []
    changes = 0
    for char in segment:
        if want_digit and char.isalpha():
            if char not in mapping:
                return None, 99
            converted.append(mapping[char])
            changes += 1
        elif not want_digit and char.isdigit():
            if char not in mapping:
                return None, 99
            converted.append(mapping[char])
            changes += 1
        else:
            converted.append(char)
    return "".join(converted), changes


def correct_plate(plate):
    """Correct common OCR confusions using the Indian plate layout.

    Returns (corrected_plate, number_of_changes) or (None, 99).
    """
    layouts = [(2, 2, 2, 4), (2, 2, 1, 4), (2, 1, 2, 4), (2, 2, 3, 4)]
    best = (None, 99)
    for state_len, district_len, series_len, number_len in layouts:
        if len(plate) != state_len + district_len + series_len + number_len:
            continue
        pos = 0
        parts = []
        total_changes = 0
        ok = True
        for length, want_digit in (
            (state_len, False),
            (district_len, True),
            (series_len, False),
            (number_len, True),
        ):
            segment = plate[pos:pos + length]
            pos += length
            mapping = LETTER_TO_DIGIT if want_digit else DIGIT_TO_LETTER
            converted, changes = _convert(segment, mapping, want_digit)
            if converted is None:
                ok = False
                break
            parts.append(converted)
            total_changes += changes
        if not ok:
            continue
        candidate = "".join(parts)
        if PLATE_PATTERN.match(candidate) and total_changes < best[1]:
            best = (candidate, total_changes)
    return best


def extract_candidates(ocr_results):
    """Turn raw OCR results into ranked plate candidates."""
    candidates = []
    seen = set()
    texts = [text for _box, text, _conf in ocr_results]
    joined = normalize_plate_text("".join(texts))
    pool = [(joined, 0.0)] if joined else []
    for _box, text, confidence in ocr_results:
        pool.append((normalize_plate_text(text), float(confidence)))
    for raw_plate, confidence in pool:
        if len(raw_plate) < 8:
            continue
        corrected, changes = correct_plate(raw_plate)
        plate = corrected if corrected else raw_plate
        if plate in seen:
            continue
        seen.add(plate)
        candidates.append(
            {
                "plate": plate,
                "raw_ocr": raw_plate,
                "corrections": changes if corrected else 0,
                "confidence": round(confidence, 3),
                "format_valid": bool(PLATE_PATTERN.match(plate)),
            }
        )
    candidates.sort(
        key=lambda item: (item["format_valid"], item["confidence"]),
        reverse=True,
    )
    return candidates


def read_plate(image_path):
    """Run OCR on one image and return plate candidates."""
    reader = get_reader()
    results = reader.readtext(
        str(image_path),
        allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    )
    raw_texts = [
        {"text": text, "confidence": round(float(conf), 3)}
        for _box, text, conf in results
    ]
    candidates = extract_candidates(results)
    best = candidates[0] if candidates else None
    return {"raw_texts": raw_texts, "candidates": candidates, "best": best}
