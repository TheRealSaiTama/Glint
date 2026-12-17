import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32
print("before awareness: screen", user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
pt = wintypes.POINT()
user32.GetCursorPos(ctypes.byref(pt))
print("before cursor", pt.x, pt.y)
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
print("after awareness: screen", user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
user32.GetCursorPos(ctypes.byref(pt))
print("after cursor", pt.x, pt.y)
try:
    dpi = user32.GetDpiForSystem()
    print("dpi", dpi, "scale", dpi / 96)
except Exception as e:
    print("dpi err", e)
for i in range(4):
    print("monitor", i, user32.GetSystemMetrics(76 + i))  # SM_XVIRTUALSCREEN=76? actually 76..79
