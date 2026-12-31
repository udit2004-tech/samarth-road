"""Create a clearly labelled synthetic demo number-plate image."""

from PIL import Image, ImageDraw, ImageFont

image = Image.new("RGB", (900, 220), "white")
draw = ImageDraw.Draw(image)
draw.rectangle([8, 8, 892, 212], outline="black", width=8)
try:
    font = ImageFont.truetype("arialbd.ttf", 120)
except OSError:
    font = ImageFont.load_default()
draw.text((70, 45), "UP25AB1234", fill="black", font=font)
image.save("sample_data/images/demo-plate.png")
print("Demo plate image created: sample_data/images/demo-plate.png")
