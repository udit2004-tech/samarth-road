"""AI detector classification tests (no model loading)."""

from app.ai_engine.detector import classify_detections


def test_classify_detections_counts():
    detections = [
        {"class_name": "bus", "confidence": 0.87},
        {"class_name": "motorcycle", "confidence": 0.8},
        {"class_name": "person", "confidence": 0.9},
        {"class_name": "person", "confidence": 0.85},
        {"class_name": "cow", "confidence": 0.75},
    ]
    summary = classify_detections(detections)
    assert summary == {
        "vehicles": 2, "persons": 2, "animals": 1, "motorcycles": 1
    }


def test_ai_analyze_requires_login(client):
    response = client.post("/api/ai/analyze", data={})
    assert response.status_code == 401
