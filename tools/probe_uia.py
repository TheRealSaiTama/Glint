"""Scratch probe: dump UIA info for the element under the cursor."""
import ctypes
import sys
import time
import uiautomation as auto


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


pt = POINT()
ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
x, y = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (pt.x, pt.y)

auto.SetGlobalSearchTimeout(0.4)
t = time.perf_counter()
ctrl = auto.ControlFromPoint(x, y)
print(f"point=({x},{y}) elapsed_ms={round((time.perf_counter()-t)*1000,1)} ctrl={ctrl}")
if not ctrl:
    raise SystemExit(0)

cur = ctrl
for depth in range(7):
    if cur is None:
        break
    info = {}
    for attr in ("ControlTypeName", "LocalizedControlType", "Name", "AutomationId", "ClassName", "HelpText", "AcceleratorKey", "ProcessId", "NativeWindowHandle"):
        try:
            info[attr] = getattr(cur, attr)
        except Exception as e:
            info[attr] = f"<err {type(e).__name__}>"
    try:
        r = cur.BoundingRectangle
        info["Rect"] = (r.left, r.top, r.right, r.bottom)
    except Exception as e:
        info["Rect"] = f"<err {e}>"
    for pat, getter in (("Value", lambda c: c.GetValuePattern().Value), ("Text", lambda c: c.GetTextPattern().DocumentRange.GetText(300))):
        try:
            info[pat] = getter(cur)
        except Exception as e:
            info[pat] = f"<{type(e).__name__}>"
    print(f"--- depth {depth} ---")
    for k, v in info.items():
        s = repr(v)
        print(f"  {k}: {s[:400]}")
    try:
        cur = cur.GetParentControl()
    except Exception as e:
        print("parent err", e)
        break
