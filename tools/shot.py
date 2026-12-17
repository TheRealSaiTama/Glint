"""DPI-aware screenshot helper. Usage: shot.py out.png [l t r b]"""
import ctypes
import sys
from PIL import ImageGrab

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
out = sys.argv[1]
bbox = tuple(int(v) for v in sys.argv[2:6]) if len(sys.argv) >= 6 else None
img = ImageGrab.grab(bbox=bbox, all_screens=True)
img.save(out)
print(out, img.size)
