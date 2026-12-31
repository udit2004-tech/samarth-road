"""First real AI detection check on a sample image."""

from pathlib import Path

from ultralytics import YOLO

MODEL_PATH = Path("ai_models/vehicle_detection/yolov8n.pt")
SAMPLE_IMAGE = "https://ultralytics.com/images/bus.jpg"


def main():
    model = YOLO(str(MODEL_PATH))
    results = model.predict(SAMPLE_IMAGE, imgsz=640, conf=0.35, verbose=False)
    result = results[0]
    print(f"Detections: {len(result.boxes)}")
    for box in result.boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])
        x1, y1, x2, y2 = [round(float(v), 1) for v in box.xyxy[0]]
        print(
            f"- {result.names[class_id]} | confidence {confidence:.2f} | "
            f"box ({x1}, {y1}) to ({x2}, {y2})"
        )
    print("AI detection check complete.")


if __name__ == "__main__":
    main()
