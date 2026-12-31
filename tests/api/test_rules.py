"""Safety rules tests."""

from app.ai_engine.rules import evaluate_detections


def test_animal_alert():
    alerts = evaluate_detections(
        {"vehicles": 0, "persons": 0, "animals": 1, "motorcycles": 0}
    )
    assert alerts[0]["event_type"] == "ANIMAL_ON_ROAD"
    assert alerts[0]["severity"] == "critical"


def test_triple_riding_alert():
    alerts = evaluate_detections(
        {"vehicles": 1, "persons": 3, "animals": 0, "motorcycles": 1}
    )
    assert alerts[0]["event_type"] == "TRIPLE_RIDING_SUSPECTED"


def test_no_alert_for_normal_scene():
    alerts = evaluate_detections(
        {"vehicles": 1, "persons": 3, "animals": 0, "motorcycles": 0}
    )
    assert alerts == []
