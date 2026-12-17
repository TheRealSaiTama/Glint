"""Win32 global hotkey manager with RegisterHotKey + low-level keyboard hook fallback."""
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
WM_APP = 0x8000
WM_GLINT_HOOK_HOTKEY = WM_APP + 1

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LWIN = 0x5B
VK_RWIN = 0x5C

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


class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


_HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM,
)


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
    """Registers global Win32 hotkeys, falling back to WH_KEYBOARD_LL if a key is already claimed."""

    def __init__(self, bindings: list[tuple[str, Callable[[], None]]]) -> None:
        self._bindings = bindings
        self._thread: threading.Thread | None = None
        self._thread_id: int = 0
        self._ready = threading.Event()
        self.registered: list[str] = []
        self.hook_registered: list[str] = []
        self.failed: list[tuple[str, int]] = []
        self._hook_proc: _HOOKPROC | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="glint-hotkeys", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)

    def stop(self) -> None:
        if self._thread_id:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    @staticmethod
    def _current_mods(user32: ctypes.WinDLL) -> int:
        mods = 0
        if user32.GetAsyncKeyState(VK_MENU) & 0x8000:
            mods |= MOD_ALT
        if user32.GetAsyncKeyState(VK_CONTROL) & 0x8000:
            mods |= MOD_CONTROL
        if user32.GetAsyncKeyState(VK_SHIFT) & 0x8000:
            mods |= MOD_SHIFT
        if (user32.GetAsyncKeyState(VK_LWIN) & 0x8000) or (user32.GetAsyncKeyState(VK_RWIN) & 0x8000):
            mods |= MOD_WIN
        return mods

    def _run(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.SetWindowsHookExW.argtypes = [
            ctypes.c_int, _HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD,
        ]
        user32.SetWindowsHookExW.restype = wintypes.HANDLE
        user32.CallNextHookEx.argtypes = [
            wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM,
        ]
        user32.CallNextHookEx.restype = ctypes.c_ssize_t
        user32.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
        user32.UnhookWindowsHookEx.restype = wintypes.BOOL
        user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user32.GetAsyncKeyState.restype = ctypes.c_short
        user32.PostThreadMessageW.argtypes = [
            wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        ]
        user32.PostThreadMessageW.restype = wintypes.BOOL
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE

        self._thread_id = kernel32.GetCurrentThreadId()

        callbacks: dict[int, Callable[[], None]] = {}
        hook_specs: list[tuple[int, int, int, str, Callable[[], None]]] = []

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
                err = ctypes.get_last_error()
                req_mods = mods & ~MOD_NOREPEAT
                hook_specs.append((idx, req_mods, vk, spec, cb))
                self.failed.append((spec, err))

        hook_handle = None
        hook_callbacks: dict[int, Callable[[], None]] = {}
        if hook_specs:
            by_vk: dict[int, list[tuple[int, int]]] = {}
            for idx, req_mods, vk, spec, cb in hook_specs:
                hook_callbacks[idx] = cb
                by_vk.setdefault(vk, []).append((idx, req_mods))
                self.hook_registered.append(spec)

            held_keys: set[tuple[int, int]] = set()
            thread_id = self._thread_id

            def _ll_proc(n_code: int, w_param: int, l_param: int) -> int:
                if n_code >= 0 and l_param:
                    kb = ctypes.cast(l_param, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
                    vk = int(kb.vkCode)
                    candidates = by_vk.get(vk)
                    if candidates:
                        if w_param in (WM_KEYDOWN, WM_SYSKEYDOWN):
                            cur_mods = self._current_mods(user32)
                            for hk_idx, req_mods in candidates:
                                if cur_mods == req_mods:
                                    key_token = (hk_idx, vk)
                                    if key_token not in held_keys:
                                        held_keys.add(key_token)
                                        user32.PostThreadMessageW(thread_id, WM_GLINT_HOOK_HOTKEY, hk_idx, 0)
                        elif w_param in (WM_KEYUP, WM_SYSKEYUP):
                            for hk_idx, _req_mods in candidates:
                                held_keys.discard((hk_idx, vk))
                return user32.CallNextHookEx(hook_handle, n_code, w_param, l_param)

            self._hook_proc = _HOOKPROC(_ll_proc)
            # For WH_KEYBOARD_LL, hMod=NULL and dwThreadId=0 works reliably across Python & frozen EXEs.
            hook_handle = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_proc, None, 0)
            if not hook_handle:
                hmod = kernel32.GetModuleHandleW(None)
                hook_handle = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_proc, hmod, 0)
            if not hook_handle:
                self.hook_registered.clear()
                hook_callbacks.clear()

        self._ready.set()
        if not callbacks and not hook_handle:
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
                elif msg.message == WM_GLINT_HOOK_HOTKEY:
                    fn = hook_callbacks.get(int(msg.wParam))
                    if fn is not None:
                        try:
                            fn()
                        except Exception:
                            pass
        finally:
            if hook_handle:
                user32.UnhookWindowsHookEx(hook_handle)
            for hk_id in callbacks:
                user32.UnregisterHotKey(None, hk_id)
