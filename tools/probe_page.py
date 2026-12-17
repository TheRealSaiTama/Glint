"""Scratch probe: list UIA descendants of the Edge demo window and test element-from-point."""
import ctypes
import sys
import time
import uiautomation as auto

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
auto.SetGlobalSearchTimeout(1.0)

t = time.perf_counter()
win = auto.WindowControl(searchDepth=1, SubName="Glint hover field notes")
print("find window ms", round((time.perf_counter() - t) * 1000, 1), "exists", win.Exists(0, 0))
if not win.Exists(0, 0):
    sys.exit(1)
r = win.BoundingRectangle
print("window rect", r.left, r.top, r.right, r.bottom)


def walk(ctrl, depth=0, maxdepth=7, count=[0]):
    if count[0] > 220 or depth > maxdepth:
        return
    try:
        name = ctrl.Name
        ct = ctrl.ControlTypeName
        rc = ctrl.BoundingRectangle
        aid = ctrl.AutomationId
    except Exception as e:
        print("  " * depth, "ERR", e)
        return
    if depth >= 1:
        label = name.replace("\n", "\\n")
        if len(label) > 85:
            label = label[:85] + "…"
        print(f"{'  '*depth}{ct} name={label!r} id={aid!r} rect=({rc.left},{rc.top},{rc.right},{rc.bottom})")
        count[0] += 1
    try:
        children = ctrl.GetChildren()
    except Exception:
        children = []
    for ch in children:
        walk(ch, depth + 1, maxdepth, count)


walk(win, 0, 7)
