"""Create a short sample road video from the sample bus image."""

from pathlib import Path

import cv2

source = Path("sample_data/images/bus.jpg")
target = Path("sample_data/videos/sample-road.mp4")
target.parent.mkdir(parents=True, exist_ok=True)

image = cv2.imread(str(source))
if image is None:
    raise SystemExit("sample_data/images/bus.jpg not found")

height, width = image.shape[:2]
crop_width = int(width * 0.75)
fps = 10
seconds = 5
writer = cv2.VideoWriter(
    str(target),
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (crop_width, height),
)
for index in range(fps * seconds):
    progress = index / max(1, fps * seconds - 1)
    start_x = int((width - crop_width) * progress)
    frame = image[:, start_x:start_x + crop_width]
    writer.write(frame)
writer.release()
print(f"Sample video created: {target}")
