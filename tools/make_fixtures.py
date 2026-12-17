"""Generate local image fixtures for Glint's manual verification."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
FIX.mkdir(parents=True, exist_ok=True)


def font(name, size, index=0):
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size, index=index)


# A poster with baked-in text: UI Automation cannot read any of this.
W, H = 760, 520
img = Image.new("RGB", (W, H), "#10251f")
d = ImageDraw.Draw(img)
d.rounded_rectangle((0, 0, W - 1, H - 1), radius=28, fill="#10251f")
d.ellipse((44, 48, 84, 88), fill="#6fe3c1")
d.text((100, 50), "FROM THE FIELD NOTES", font=font("segoeuib.ttf", 24), fill="#9fe9d6")
d.text((44, 128), "Hover on a picture.", font=font("segoeuib.ttf", 54), fill="#f6f8fb")
d.text((44, 198), "It still has something", font=font("segoeuib.ttf", 54), fill="#f6f8fb")
d.text((44, 268), "to say.", font=font("segoeuib.ttf", 54), fill="#6fe3c1")
d.line((44, 354, W - 44, 354), fill="#2e5a50", width=2)
d.text((44, 384), "Windows OCR reads this poster locally.", font=font("segoeui.ttf", 31), fill="#b8cfc8")
d.text((44, 430), "No label. No network. No API key.", font=font("segoeui.ttf", 31), fill="#b8cfc8")
img.save(FIX / "poster.png")

# A screenshot-like image for desktop viewer fallback tests.
img2 = Image.new("RGB", (1000, 620), "#f4f1ea")
d = ImageDraw.Draw(img2)
d.text((54, 44), "WEEKEND READING LIST", font=font("segoeuib.ttf", 24), fill="#9a5b2c")
d.text((54, 96), "The quiet power of a good question", font=font("segoeuib.ttf", 48), fill="#1c2430")
d.text((54, 186), "A good question does more than request an answer.", font=font("segoeui.ttf", 29), fill="#354357")
d.text((54, 230), "It changes what the other person notices.", font=font("segoeui.ttf", 29), fill="#354357")
d.rounded_rectangle((54, 324, 946, 566), radius=20, fill="#e7e0d2")
d.text((86, 354), "01  Ask what they are trying to make true.", font=font("segoeuib.ttf", 30), fill="#1c2430")
d.text((86, 410), "02  Ask what would change their mind.", font=font("segoeuib.ttf", 30), fill="#1c2430")
d.text((86, 466), "03  Ask what they would try first.", font=font("segoeuib.ttf", 30), fill="#1c2430")
d.text((86, 520), "Notes for the Glint OCR fallback test.", font=font("segoeui.ttf", 22), fill="#5a6677")
img2.save(FIX / "sample-page.png")

# Tiny square icon used by the test image viewer window.
icon = Image.new("RGBA", (64, 64), "#11151c")
di = ImageDraw.Draw(icon)
di.ellipse((14, 14, 50, 50), fill="#6fe3c1")
icon.save(FIX / "viewer-icon.png")

print("fixtures written to", FIX)
