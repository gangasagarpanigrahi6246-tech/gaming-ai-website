from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import uuid

BASE_DIR = Path(__file__).resolve().parent
THUMBNAIL_DIR = BASE_DIR / "thumbnails"
THUMBNAIL_DIR.mkdir(exist_ok=True)

def generate_thumbnail(title: str, game: str):
    title = title.strip()[:100]
    game = game.strip()[:40]

    if not title or not game:
        raise ValueError("Title and game are required")

    image = Image.new("RGB", (1280, 720), (20, 20, 45))
    draw = ImageDraw.Draw(image)

    for y in range(720):
        color = (
            max(0, 30 - y // 30),
            max(0, 50 - y // 20),
            min(100, 70 + y // 10)
        )
        draw.line((0, y, 1280, y), fill=color)

    try:
        font_large = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            76
        )
        font_small = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            42
        )
    except OSError:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()

    draw.rounded_rectangle(
        (55, 55, 1225, 665),
        radius=35,
        outline=(255, 190, 30),
        width=8
    )

    draw.text(
        (90, 110),
        game.upper(),
        font=font_small,
        fill=(255, 190, 30)
    )

    words = title.split()
    lines = []
    current = ""

    for word in words:
        test = (current + " " + word).strip()
        if draw.textbbox((0, 0), test, font=font_large)[2] > 1080:
            if current:
                lines.append(current)
            current = word
        else:
            current = test

    if current:
        lines.append(current)

    y = 260
    for line in lines[:3]:
        draw.text(
            (90, y),
            line,
            font=font_large,
            fill="white",
            stroke_width=4,
            stroke_fill="black"
        )
        y += 110

    draw.text(
        (90, 590),
        "GAMING AI STUDIO",
        font=font_small,
        fill=(255, 190, 30)
    )

    filename = str(uuid.uuid4()) + ".jpg"
    output_path = THUMBNAIL_DIR / filename
    image.save(output_path, quality=92)

    return filename
  
