"""Restore, position and focus a window by title substring. Usage: focuswin.py <substr> [x y w h]"""
import ctypes
import sys
import time
from ctypes import wintypes

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
user32 = ctypes.windll.user32
needle = sys.argv[1].lower()
found = []

EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def cb(hwnd, lparam):
    n = user32.GetWindowTextLengthW(hwnd)
    if n > 0:
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if needle in buf.value.lower():
            found.append((hwnd, buf.value))
    return True

user32.EnumWindows(EnumWindowsProc(cb), 0)
if not found:
    print("no window matching", needle)
    raise SystemExit(1)
hwnd, title = found[0]
SW_RESTORE = 9
user32.ShowWindow(hwnd, SW_RESTORE)
if len(sys.argv) >= 6:
    x, y, w, h = (int(v) for v in sys.argv[2:6])
    user32.SetWindowPos(hwnd, 0, x, y, w, h, 0x0004 | 0x0010 | 0x0040)  # NOZORDER|NOACTIVATE|SHOWWINDOW
# Press Alt briefly so Windows permits SetForegroundWindow from this process.
user32.keybd_event(0x12, 0, 0, 0)
user32.keybd_event(0x12, 0, 2, 0)
user32.SetForegroundWindow(hwnd)
user32.BringWindowToTop(hwnd)
time.sleep(0.4)
fg = user32.GetForegroundWindow()
fb = ctypes.create_unicode_buffer(300)
user32.GetWindowTextW(fg, fb, 300)
print(f"focused hwnd=0x{hwnd:08x} title={title!r}; foreground now={fb.value!r}")
