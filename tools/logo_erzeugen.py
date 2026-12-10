"""Erzeugt assets/kortan.png, assets/kortan.ico, assets/logo-128.png und assets/wizard-small.bmp.

Motiv: Lupe über drei Textzeilen auf dunklem, abgerundetem Quadrat.
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
S = 1024  # Arbeitsgröße, wird für saubere Kanten verkleinert
BG = (13, 17, 23)
ACCENT = (47, 212, 191)
LINE = (154, 168, 182)


def draw() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((32, 32, S - 32, S - 32), radius=210, fill=BG, outline=(42, 52, 65), width=16)
    # Textzeilen
    for i, width in enumerate((520, 440, 300)):
        y = 270 + i * 120
        d.rounded_rectangle((190, y, 190 + width, y + 52), radius=26, fill=LINE)
    # Lupe
    cx, cy, r = 600, 560, 200
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BG + (235,), outline=ACCENT, width=64)
    d.line((cx + 140, cy + 140, 850, 850), fill=ACCENT, width=96)
    d.ellipse((850 - 48, 850 - 48, 850 + 48, 850 + 48), fill=ACCENT)
    # Funke (KI)
    sx, sy = 600, 560
    d.polygon([(sx, sy - 90), (sx + 24, sy - 24), (sx + 90, sy), (sx + 24, sy + 24),
               (sx, sy + 90), (sx - 24, sy + 24), (sx - 90, sy), (sx - 24, sy - 24)], fill=ACCENT)
    return img


def main() -> None:
    img = draw()
    (ROOT / "assets").mkdir(exist_ok=True)
    img.resize((256, 256), Image.LANCZOS).save(ROOT / "assets" / "kortan.png")
    img.resize((256, 256), Image.LANCZOS).save(
        ROOT / "assets" / "kortan.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )
    # Kleines Logo, z. B. für die Hauptseite (company-website)
    img.resize((128, 128), Image.LANCZOS).save(ROOT / "assets" / "logo-128.png")
    # Kleines Bild für den Installer-Assistenten (55x58 bzw. 2x)
    small = Image.new("RGB", (110, 116), (255, 255, 255))
    small.paste(img.resize((100, 100), Image.LANCZOS), (5, 8), img.resize((100, 100), Image.LANCZOS))
    small.save(ROOT / "assets" / "wizard-small.bmp")
    print("Logos erzeugt")


if __name__ == "__main__":
    main()
