"""Video frame sampling and detection aggregation."""

from pathlib import Path

from app.ai_engine.detector import classify_detections, get_model


def aggregate_frames(frames):
    """Combine per-frame summaries into maximum observed counts."""
    keys = ["vehicles", "persons", "animals", "motorcycles"]
    maximum = {key: 0 for key in keys}
    for frame in frames:
        for key in keys:
            maximum[key] = max(maximum[key], int(frame.get(key, 0)))
    return maximum


def analyze_video(video_path, max_frames=30):
    """Sample about one frame per second and run YOLO on each."""
    import cv2

    capture = cv2.VideoCapture(str(Path(video_path)))
    if not capture.isOpened():
        raise ValueError("Video could not be opened.")
    fps = capture.get(cv2.CAP_PROP_FPS) or 25
    step = max(1, int(round(fps)))
    model = get_model()
    frames = []
    frame_index = 0
    try:
        while len(frames) < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            if frame_index % step == 0:
                result = model.predict(
                    frame, imgsz=640, conf=0.35, verbose=False
                )[0]
                detections = []
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    detections.append(
                        {
                            "class_name": result.names[class_id],
                            "confidence": round(float(box.conf[0]), 2),
                        }
                    )
                summary = classify_detections(detections)
                summary["second"] = round(frame_index / fps, 1)
                frames.append(summary)
            frame_index += 1
    finally:
        capture.release()
    if not frames:
        raise ValueError("No readable frames were found in the video.")
    return {
        "frames_analyzed": len(frames),
        "frames": frames,
        "summary": aggregate_frames(frames),
        "model_version": "yolov8n-coco",
    }


