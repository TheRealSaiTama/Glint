"""Win32 global hotkey manager supporting multiple shortcuts (no admin rights required)."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import threading
from typing import Callable

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

_SPECIAL_VKS: dict[str, int] = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
}


def parse_hotkey(spec: str) -> tuple[int, int]:
    """Parse a hotkey string like 'alt+g' or 'ctrl+shift+space' into (modifiers, vk)."""
    parts = [p.strip().lower() for p in spec.split("+") if p.strip()]
    if not parts:
        raise ValueError("Hotkey cannot be empty")

    mods = MOD_NOREPEAT
    vk = 0
    for part in parts:
        if part in ("alt", "menu"):
            mods |= MOD_ALT
        elif part in ("ctrl", "control"):
            mods |= MOD_CONTROL
        elif part == "shift":
            mods |= MOD_SHIFT
        elif part in ("win", "super", "meta"):
            mods |= MOD_WIN
        elif part in _SPECIAL_VKS:
            vk = _SPECIAL_VKS[part]
        elif len(part) == 1 and part.isalnum():
            vk = ord(part.upper())
        else:
            raise ValueError(f"Unsupported key token in hotkey: {part!r}")

    if vk == 0:
        raise ValueError(f"Hotkey {spec!r} must include a non-modifier key")
    return mods, vk


class GlobalHotkeyManager:
    """Registers one or more global Win32 hotkeys on a dedicated message thread."""

    def __init__(self, bindings: list[tuple[str, Callable[[], None]]]) -> None:
        self._bindings = bindings
        self._thread: threading.Thread | None = None
        self._thread_id: int = 0
        self._ready = threading.Event()
        self.registered: list[str] = []
        self.failed: list[tuple[str, int]] = []

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="glint-hotkeys", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)

    def stop(self) -> None:
        if self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()

        callbacks: dict[int, Callable[[], None]] = {}
        for idx, (spec, cb) in enumerate(self._bindings, start=1):
            if not spec:
                continue
            try:
                mods, vk = parse_hotkey(spec)
            except ValueError:
                self.failed.append((spec, -1))
                continue
            if user32.RegisterHotKey(None, idx, mods, vk):
                callbacks[idx] = cb
                self.registered.append(spec)
            else:
                self.failed.append((spec, ctypes.get_last_error()))

        self._ready.set()
        if not callbacks:
            return

        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    fn = callbacks.get(int(msg.wParam))
                    if fn is not None:
                        try:
                            fn()
                        except Exception:
                            pass
        finally:
            for hk_id in callbacks:
                user32.UnregisterHotKey(None, hk_id)
