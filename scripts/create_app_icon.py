from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

size = 1024
img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Rounded icon background.
radius = 180
bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
bg_draw = ImageDraw.Draw(bg)
bg_draw.rounded_rectangle((42, 42, size - 42, size - 42), radius=radius, fill=(14, 46, 55, 255))

# Soft teal-to-charcoal lighting.
for y in range(size):
    t = y / size
    r = int(20 * (1 - t) + 8 * t)
    g = int(112 * (1 - t) + 38 * t)
    b = int(123 * (1 - t) + 48 * t)
    ImageDraw.Draw(bg).line((42, y, size - 42, y), fill=(r, g, b, 60))

shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
ImageDraw.Draw(shadow).rounded_rectangle((70, 78, size - 38, size - 18), radius=radius, fill=(0, 0, 0, 95))
shadow = shadow.filter(ImageFilter.GaussianBlur(35))
img.alpha_composite(shadow)
img.alpha_composite(bg)

# Microphone silhouette.
gold = (244, 183, 72, 255)
gold_dark = (191, 125, 39, 255)
teal_light = (104, 225, 214, 255)
white = (238, 252, 249, 255)

mic_x = size // 2
mic_top = 210
mic_w = 210
mic_h = 410
draw.rounded_rectangle(
    (mic_x - mic_w // 2, mic_top, mic_x + mic_w // 2, mic_top + mic_h),
    radius=105,
    fill=(236, 249, 246, 255),
)
draw.rounded_rectangle(
    (mic_x - mic_w // 2 + 28, mic_top + 38, mic_x + mic_w // 2 - 28, mic_top + mic_h - 34),
    radius=74,
    fill=(24, 91, 98, 255),
)

# Voice waveform lines across the microphone.
for i in range(7):
    x = mic_x - 170 + i * 56
    h = 58 + int(88 * abs(math.sin(i * 1.15)))
    color = gold if i % 2 else teal_light
    draw.rounded_rectangle((x - 12, 430 - h, x + 12, 430 + h), radius=12, fill=color)

# Mic stand.
draw.arc((270, 470, 754, 760), start=20, end=160, fill=white, width=42)
draw.rounded_rectangle((mic_x - 24, 680, mic_x + 24, 805), radius=24, fill=white)
draw.rounded_rectangle((340, 795, 684, 850), radius=28, fill=white)

# AI sparkle.
cx, cy = 735, 255
spark = [(cx, cy - 86), (cx + 24, cy - 24), (cx + 86, cy), (cx + 24, cy + 24), (cx, cy + 86), (cx - 24, cy + 24), (cx - 86, cy), (cx - 24, cy - 24)]
draw.polygon(spark, fill=gold)
draw.ellipse((722, 242, 748, 268), fill=(255, 246, 196, 255))

# Subtle highlight.
highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
ImageDraw.Draw(highlight).rounded_rectangle((68, 64, size - 74, 410), radius=150, fill=(255, 255, 255, 34))
img.alpha_composite(highlight)

png_path = ASSETS / "app_icon.png"
ico_path = ASSETS / "app_icon.ico"
img.save(png_path)
img.save(ico_path, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print(png_path)
print(ico_path)
