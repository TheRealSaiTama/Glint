"""Smoke-test a built Glint executable: launch it, hover a test window, screenshot the card.

Usage: .venv\\Scripts\\python.exe packaging\\smoke_test.py <path-to-Glint.exe> <out.png>

The test window is a small Tk window on the left monitor. A mouse hook swallows
physical mouse input only for the few seconds of the actual hover, so the cursor
can rest long enough for the card to appear even on a busy machine.
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageChops, ImageGrab, ImageStat

u = ctypes.windll.user32
k = ctypes.windll.kernel32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
u.SetWindowPos.restype = wintypes.BOOL
u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
u.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
u.GetForegroundWindow.restype = wintypes.HWND
u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u.WindowFromPoint.argtypes = [wintypes.POINT]
u.WindowFromPoint.restype = wintypes.HWND
u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
u.GetAncestor.restype = wintypes.HWND
u.IsWindowVisible.argtypes = [wintypes.HWND]
u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]

WH_MOUSE_LL = 14
LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
BBOX = (0, 0, 1920, 1080)
TARGET_XY = (700, 430)
HOVER_MS = 6500


def cursor() -> tuple[int, int]:
    p = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def wtext(hwnd: int) -> str:
    b = ctypes.create_unicode_buffer(300)
    u.GetWindowTextW(hwnd, b, 300)
    return b.value


def wclass(hwnd: int) -> str:
    b = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(hwnd, b, 128)
    return b.value


def fg() -> tuple[int, str]:
    h = u.GetForegroundWindow()
    return h, wtext(h or 0)


def _pid_tree(root_pid: int) -> set[int]:
    """Return root_pid plus any direct/indirect child PIDs (PyInstaller onefile spawns a child)."""
    pids = {root_pid}
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId | ConvertTo-Json -Compress"],
            text=True,
            timeout=5,
        )
        rows = json.loads(out) if out.strip() else []
        if isinstance(rows, dict):
            rows = [rows]
        changed = True
        while changed:
            changed = False
            for r in rows:
                p, pp = int(r.get("ProcessId") or 0), int(r.get("ParentProcessId") or 0)
                if pp in pids and p and p not in pids:
                    pids.add(p)
                    changed = True
    except Exception:
        pass
    return pids


def windows_for_class(prefix: str, pid: int | None = None) -> list[int]:
    allowed = _pid_tree(pid) if pid is not None else None
    res = []

    def cb(hwnd, lp):
        if wclass(hwnd).startswith(prefix):
            if allowed is None:
                res.append(hwnd)
            else:
                p = wintypes.DWORD()
                u.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
                if p.value in allowed:
                    res.append(hwnd)
        return True

    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return res


def overlay_info(pid: int) -> dict:
    out = {"foreground": {"hwnd": hex(fg()[0]), "title": fg()[1]}}
    for hwnd in windows_for_class("GlintPearlWindow", pid):
        vis = bool(u.IsWindowVisible(hwnd))
        r = wintypes.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(r))
        ex = u.GetWindowLongPtrW(hwnd, -20)
        info = {
            "hwnd": hex(hwnd),
            "visible": vis,
            "rect": [r.left, r.top, r.right, r.bottom],
            "topmost": bool(ex & 0x8),
            "layered": bool(ex & 0x80000),
            "transparent": bool(ex & 0x20),
            "noactivate": bool(ex & 0x08000000),
        }
        if vis and r.right > r.left:
            cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
            under = u.WindowFromPoint(wintypes.POINT(cx, cy))
            root = u.GetAncestor(under, 2) or under
            info["hit_center"] = {"hwnd": hex(under), "class": wclass(under), "root_class": wclass(root), "root_title": wtext(root)}
        out["overlay"] = info
        break
    return out


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    exe = Path(sys.argv[1]).resolve()
    out_png = Path(sys.argv[2]).resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_json = out_png.with_suffix(".json")
    if not exe.is_file():
        print("missing exe:", exe)
        return 2

    import tkinter as tk

    root = tk.Tk()
    root.title("Glint Packaging Smoke Target")
    root.configure(bg="#0f141c")
    root.geometry("640x250+380+300")
    root.attributes("-topmost", True)
    tk.Label(root, text="GLINT PACKAGED BUILD CHECK", bg="#0f141c", fg="#6fe3c1", font=("Segoe UI Semibold", 11)).pack(pady=(22, 6))
    tk.Label(root, text="Rest the cursor here to prove the installed app works.", bg="#0f141c", fg="#f3f6fa", font=("Segoe UI Semibold", 18)).pack()
    tk.Label(root, text="If Glint's card appears beside this line, the bundled executable started, loaded its configuration and read the screen.", bg="#0f141c", fg="#9aa8bb", font=("Segoe UI", 11), wraplength=560, justify="left").pack(pady=14)
    root.update()
    root.update_idletasks()

    overlay_ready = threading.Event()
    hook_ready = threading.Event()
    done = threading.Event()
    result: dict = {"exe": str(exe), "started": False, "errors": []}
    state: dict = {"hook": None, "proc": None}
    hook_ref = HOOKPROC(lambda nCode, wParam, lParam: 1)
    orig_cursor = cursor()
    orig_fg = fg()


    def worker() -> None:
        env = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
            env.pop(key, None)
        proc = None
        try:
            t0 = time.perf_counter()
            # Run from a neutral directory: a frozen build must find .env beside the exe itself.
            proc = subprocess.Popen([str(exe)], cwd=tempfile.gettempdir(), env=env)
            state["proc"] = proc
            overlay_hwnd = None
            deadline = t0 + 30.0
            while time.perf_counter() < deadline:
                if proc.poll() is not None:
                    crash = exe.with_name("glint-crash.log")
                    detail = crash.read_text(encoding="utf-8", errors="replace")[-1500:] if crash.exists() else ""
                    result["errors"].append(f"Glint exited early with code {proc.returncode}. {detail}")
                    return
                found = windows_for_class("GlintPearlWindow", proc.pid)
                if found:
                    overlay_hwnd = found[0]
                    break
                time.sleep(0.2)
            if not overlay_hwnd:
                result["errors"].append("Glint overlay window did not appear within 30s")
                return
            result["started"] = True
            result["startup_seconds"] = round(time.perf_counter() - t0, 2)
            result["pid"] = proc.pid
            result["overlay_hwnd"] = hex(overlay_hwnd)
            time.sleep(0.9)

            # Let main thread install the brief mouse hook before taking the pointer.
            overlay_ready.set()
            hook_ready.wait(5.0)
            time.sleep(0.15)

            before = ImageGrab.grab(bbox=BBOX, all_screens=True)
            before.save(out_png.with_name(out_png.stem + "-before.png"))
            u.SetCursorPos(*TARGET_XY)
            time.sleep(HOVER_MS / 1000.0)
            pos = cursor()
            shot = ImageGrab.grab(bbox=BBOX, all_screens=True)
            shot.save(out_png)
            after = overlay_info(proc.pid)
            diff = ImageChops.difference(before.convert("RGB"), shot.convert("RGB"))
            changed = sum(1 for px in diff.getdata() if px != (0, 0, 0))
            result.update({
                "hover_target": list(TARGET_XY),
                "cursor_at_snapshot": list(pos),
                "foreground_before": {"hwnd": hex(orig_fg[0]), "title": orig_fg[1]},
                "at_snapshot": after,
                "changed_pixels": changed,
                "screenshot": str(out_png),
            })
            ov = after.get("overlay")
            result["card_shown"] = bool(ov and ov["visible"] and (ov["rect"][2] - ov["rect"][0]) > 100)

            # Move away to an empty corner and confirm the card hides.
            u.SetCursorPos(20, 20)
            time.sleep(0.35)
            result["after_move_away"] = overlay_info(proc.pid)
            ov2 = result["after_move_away"].get("overlay")
            result["card_hidden_after_move"] = not bool(ov2 and ov2["visible"])
        except Exception as e:  # noqa: BLE001
            result["errors"].append(repr(e))
        finally:
            if proc is not None and proc.poll() is None:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, text=True)
            u.SetCursorPos(*orig_cursor)
            result["cursor_restored"] = list(cursor())
            done.set()

    def poll() -> None:
        if overlay_ready.is_set() and state["hook"] is None:
            state["hook"] = u.SetWindowsHookExW(WH_MOUSE_LL, hook_ref, None, 0)
            hook_ready.set()
        if done.is_set():
            root.quit()
            return
        root.after(40, poll)

    threading.Thread(target=worker, name="glint-smoke", daemon=True).start()
    root.after(40, poll)
    root.mainloop()
    try:
        root.destroy()
    except Exception:
        pass
    if state["hook"]:
        u.UnhookWindowsHookEx(state["hook"])
    u.SetCursorPos(*orig_cursor)

    ok = bool(result.get("started") and result.get("card_shown") and result.get("card_hidden_after_move") and not result["errors"])
    result["ok"] = ok
    out_json.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
