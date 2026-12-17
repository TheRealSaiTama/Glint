"""Scratch probe for Windows OCR and UI Automation APIs (not part of Glint)."""
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
from winrt.windows.storage.streams import DataWriter
from winrt.windows.globalization import Language

print("langs:", [(l.language_tag, l.display_name) for l in OcrEngine.available_recognizer_languages])
eng = OcrEngine.try_create_from_user_profile_languages()
print("user-profile engine:", eng)
if eng:
    print("engine lang:", eng.recognizer_language.language_tag, "maxdim", OcrEngine.max_image_dimension)
print("SoftwareBitmap members:", [m for m in dir(SoftwareBitmap) if not m.startswith("_")])
print("formats:", [m for m in dir(BitmapPixelFormat) if not m.startswith("_")])
print("alpha:", [m for m in dir(BitmapAlphaMode) if not m.startswith("_")])
print("DataWriter:", [m for m in dir(DataWriter) if not m.startswith("_")])

import uiautomation as auto

print("uia timeout funcs:", [n for n in dir(auto) if "Timeout" in n])
print("ControlFromPoint sig:", auto.ControlFromPoint.__doc__)
