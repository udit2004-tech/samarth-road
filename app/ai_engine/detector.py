"""YOLO-based road scene detector."""

from pathlib import Path

MODEL_PATH = Path("ai_models/vehicle_detection/yolov8n.pt")
MODEL_VERSION = "yolov8n-coco"

VEHICLE_CLASSES = {"bicycle", "car", "motorcycle", "bus", "truck"}
ANIMAL_CLASSES = {"cow", "horse", "dog", "sheep", "elephant", "bear", "zebra", "giraffe"}
PERSON_CLASSES = {"person"}
RELEVANT_CLASSES = VEHICLE_CLASSES | ANIMAL_CLASSES | PERSON_CLASSES

_model = None


def get_model():
    """Load the model once, lazily, so the dashboard stays light."""
    global _model
    if _model is None:
        from ultralytics import YOLO

        _model = YOLO(str(MODEL_PATH))
    return _model


def classify_detections(detections):
    """Summarise detections into road-safety counts."""
    summary = {"vehicles": 0, "persons": 0, "animals": 0, "motorcycles": 0}
    for item in detections:
        name = item["class_name"]
        if name in VEHICLE_CLASSES:
            summary["vehicles"] += 1
        if name in PERSON_CLASSES:
            summary["persons"] += 1
        if name in ANIMAL_CLASSES:
            summary["animals"] += 1
        if name == "motorcycle":
            summary["motorcycles"] += 1
    return summary


def analyze_image(image_path, annotated_path):
    """Run detection on one image and save an annotated copy."""
    model = get_model()
    results = model.predict(str(image_path), imgsz=640, conf=0.35, verbose=False)
    result = results[0]
    detections = []
    for box in result.boxes:
        class_name = result.names[int(box.cls[0])]
        if class_name not in RELEVANT_CLASSES:
            continue
        detections.append(
            {
                "class_name": class_name,
                "confidence": round(float(box.conf[0]), 3),
                "box": [round(float(v), 1) for v in box.xyxy[0]],
            }
        )
    result.save(filename=str(annotated_path))
    return {
        "detections": detections,
        "summary": classify_detections(detections),
        "model_version": MODEL_VERSION,
    }
