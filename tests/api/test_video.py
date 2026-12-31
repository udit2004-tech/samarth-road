"""Video aggregation tests."""

from app.ai_engine.video import aggregate_frames


def test_aggregate_frames_uses_maximum_counts():
    frames = [
        {"vehicles": 2, "persons": 1, "animals": 0, "motorcycles": 1},
        {"vehicles": 5, "persons": 3, "animals": 1, "motorcycles": 2},
        {"vehicles": 3, "persons": 2, "animals": 0, "motorcycles": 0},
    ]
    assert aggregate_frames(frames) == {
        "vehicles": 5,
        "persons": 3,
        "animals": 1,
        "motorcycles": 2,
    }
