"""Scratch probe: run Windows OCR on a synthetic Pillow image."""
import asyncio
import time
from PIL import Image, ImageDraw, ImageFont
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
from winrt.windows.storage.streams import DataWriter

print(SoftwareBitmap.copy_from_buffer.__doc__)

img = Image.new("RGB", (600, 150), "#11151c")
d = ImageDraw.Draw(img)
d.text((20, 20), "Glint reads this text from a screenshot", fill="white", font=ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 24))
d.text((20, 70), "Second line: hover, understand, move on.", fill="#7ce3c4", font=ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 20))
img.save(r"D:\Projects\Glint\tools\probe_ocr.png")


async def ocr(pil_img):
    rgba = pil_img.convert("RGBA")
    data = rgba.tobytes("raw", "BGRA")
    writer = DataWriter()
    writer.write_bytes(data)
    buf = writer.detach_buffer()
    writer.close()
    bitmap = SoftwareBitmap(BitmapPixelFormat.BGRA8, pil_img.width, pil_img.height, BitmapAlphaMode.IGNORE)
    bitmap.copy_from_buffer(buf)
    print("bitmap:", bitmap.pixel_width, bitmap.pixel_height, bitmap.bitmap_alpha_mode)
    engine = OcrEngine.try_create_from_user_profile_languages()
    t = time.perf_counter()
    result = await engine.recognize_async(bitmap)
    print("ocr time ms:", round((time.perf_counter() - t) * 1000, 1))
    print("text:", repr(result.text))
    for line in result.lines:
        print(" line:", repr(line.text), [(w.text, w.bounding_rect.x, w.bounding_rect.y, w.bounding_rect.width, w.bounding_rect.height) for w in line.words])
    bitmap.close()

asyncio.run(ocr(img))
