"""Scratch probe: locate demo page elements and test ControlFromPoint on each."""
import ctypes
import sys
import time
import uiautomation as auto

ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
auto.SetGlobalSearchTimeout(1.0)
win = auto.WindowControl(searchDepth=1, SubName="Glint hover field notes")
if not win.Exists(0, 0):
    print("window not found")
    sys.exit(1)


def show(tag, ctrl):
    try:
        r = ctrl.BoundingRectangle
        print(f"{tag}: {ctrl.ControlTypeName} name={ctrl.Name!r} rect=({r.left},{r.top},{r.right},{r.bottom}) value={ctrl.GetValuePattern().Value!r}")
    except Exception as e:
        print(tag, "ERR", repr(e))


# Walk for names containing interesting strings
want = ["This paragraph", "It also recognises", "Read the field guide", "Save changes", "Share notes", "Project name", "Glint first version", "Picture with no alt", "Canvas-rendered", "CANVAS FIELD NOTE"]
found = []


def walk(ctrl, depth=0):
    if depth > 22 or len(found) > 40:
        return
    try:
        name = ctrl.Name or ""
        ct = ctrl.ControlTypeName
        r = ctrl.BoundingRectangle
    except Exception:
        return
    for w in want:
        if w.lower() in name.lower():
            found.append((w, ct, name, (r.left, r.top, r.right, r.bottom), ctrl))
    try:
        kids = ctrl.GetChildren()
    except Exception:
        kids = []
    for k in kids:
        walk(k, depth + 1)


walk(win)
for w, ct, name, rect, ctrl in found:
    print(f"[{w}] {ct} name={name!r} rect={rect}")
