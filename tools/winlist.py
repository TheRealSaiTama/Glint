"""List visible top-level windows (physical pixels) for verification."""
import ctypes
from ctypes import wintypes
import os

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
user32 = ctypes.windll.user32
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]


def proc_name(pid):
    try:
        import win32process, win32api
        h = win32api.OpenProcess(0x1000, False, pid)
        return os.path.basename(win32process.GetModuleFileNameEx(h, 0))
    except Exception:
        return "?"


def cb(hwnd, lparam):
    if not user32.IsWindowVisible(hwnd):
        return True
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return True
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    if r.right - r.left < 40 or r.bottom - r.top < 30:
        return True
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    print(f"hwnd=0x{hwnd:08x} pid={pid.value:<6} {proc_name(pid.value):<26} rect=({r.left},{r.top},{r.right},{r.bottom}) title={buf.value!r}")
    return True


fg = user32.GetForegroundWindow()
buf = ctypes.create_unicode_buffer(300)
user32.GetWindowTextW(fg, buf, 300)
print(f"FOREGROUND hwnd=0x{fg:08x} title={buf.value!r}")
user32.EnumWindows(EnumWindowsProc(cb), 0)
