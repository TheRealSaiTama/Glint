"""Main Glint background application: blink-fast full-screen + line solver with ON/OFF & Pin shortcuts."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import math
import threading
import time

from glint.ai import ContextAnalyzer, HoverInsight
from glint.capture import (
    capture_hover_context,
    enable_dpi_awareness,
    probe_fast,
)
from glint.config import GlintConfig
from glint.hotkey import GlobalHotkeyManager
from glint.overlay import CursorTooltip


class GlintApp:
    def __init__(self, config: GlintConfig) -> None:
        enable_dpi_awareness()
        self.config = config
        self.analyzer = ContextAnalyzer(config)
        self.tooltip = CursorTooltip(on_cursor_tick=self._on_cursor_tick)

        self._enabled = True
        self._pinned = False
        self._seq = 0
        self._last_xy: tuple[int, int] = (-9999, -9999)
        self._last_move_ts = time.monotonic()
        self._dispatched_seq = -1
        self._done_seq = -1
        self._anchor_xy: tuple[int, int] = (-9999, -9999)
        self._card_shown = False
        self._state_lock = threading.Lock()
        self._worker_sem = threading.Semaphore(1)

        bindings = [
            (config.toggle_hotkey, self._toggle_enabled),
            ("ctrl+shift+space", self._toggle_enabled),
            (config.pin_hotkey, self._toggle_pin),
        ]
        # Deduplicate hotkey specs while preserving order
        seen: set[str] = set()
        unique_bindings = []
        for spec, cb in bindings:
            if spec and spec not in seen:
                seen.add(spec)
                unique_bindings.append((spec, cb))
        self._hotkeys = GlobalHotkeyManager(unique_bindings)

    def _toggle_enabled(self) -> None:
        self._enabled = not self._enabled
        self._pinned = False
        self.tooltip.set_pinned(False)
        self.tooltip.set_enabled(self._enabled)
        with self._state_lock:
            self._seq += 1
            self._anchor_xy = (-9999, -9999)
            self._card_shown = False
            self._last_move_ts = time.monotonic()

        if self._enabled:
            self.tooltip.show_toast("Glint · On", duration_s=0.85)
        else:
            self.tooltip.show_toast("Glint · Off", duration_s=0.85)
        print(f"Glint: {'ON' if self._enabled else 'OFF'}", flush=True)

    def _toggle_pin(self) -> None:
        if not self._enabled:
            return
        if not self._pinned and not self._card_shown:
            return
        self._pinned = not self._pinned
        self.tooltip.set_pinned(self._pinned)
        if not self._pinned:
            with self._state_lock:
                self._seq += 1
                self._anchor_xy = (-9999, -9999)
                self._card_shown = False
                self._last_move_ts = time.monotonic()
            self.tooltip.show_toast("Unpinned", duration_s=0.7)
        print(f"Glint pin: {'PINNED' if self._pinned else 'UNPINNED'}", flush=True)

    def _on_cursor_tick(self, x: int, y: int) -> None:
        if not self._enabled or self._pinned:
            return

        now = time.monotonic()
        move_dist = math.hypot(x - self._last_xy[0], y - self._last_xy[1])
        if move_dist >= 3.5:
            self._last_xy = (x, y)
            self._last_move_ts = now
            dist_from_anchor = math.hypot(x - self._anchor_xy[0], y - self._anchor_xy[1])
            if dist_from_anchor >= 22.0:
                with self._state_lock:
                    self._seq += 1
                    self._anchor_xy = (-9999, -9999)
                if self._card_shown:
                    self._card_shown = False
                    self.tooltip.fade_out()
            return

        still_ms = (now - self._last_move_ts) * 1000.0
        with self._state_lock:
            seq = self._seq
            dist_from_anchor = math.hypot(x - self._anchor_xy[0], y - self._anchor_xy[1])

        if dist_from_anchor < 18.0:
            return

        if (
            still_ms >= self.config.dwell_ms
            and self._dispatched_seq != seq
            and self._done_seq != seq
        ):
            self._dispatched_seq = seq
            threading.Thread(
                target=self._run_analysis,
                args=(seq, x, y),
                name="glint-analyze",
                daemon=True,
            ).start()

    def _is_current(self, seq: int) -> bool:
        with self._state_lock:
            return self._enabled and self._seq == seq

    def _run_analysis(self, seq: int, x: int, y: int) -> None:
        if not self._worker_sem.acquire(blocking=False):
            if self._is_current(seq):
                self._dispatched_seq = -1
            return

        try:
            if not self._is_current(seq):
                return

            probe = probe_fast(x, y)
            if not self._is_current(seq):
                return

            key = probe.element_cache_key()
            cached = self.analyzer.get_cached(key)
            if cached is not None:
                with self._state_lock:
                    self._done_seq = seq
                    self._anchor_xy = (x, y)
                if cached.is_skip or not cached.text.strip():
                    self._card_shown = False
                    self.tooltip.fade_out()
                else:
                    self._card_shown = True
                    self.tooltip.set_insight(cached)
                return

            self._card_shown = True
            self.tooltip.show_thinking()

            ctx = capture_hover_context(
                x=x,
                y=y,
                fast_probe=probe,
                include_ocr=False,
            )
            if not self._is_current(seq):
                return

            def on_partial(partial: HoverInsight) -> None:
                if self._is_current(seq):
                    self._card_shown = True
                    self.tooltip.set_insight(partial)

            insight = self.analyzer.analyze(
                ctx,
                cache_key=key,
                on_partial=on_partial,
                should_abort=lambda: not self._is_current(seq),
            )
            if not self._is_current(seq):
                return

            with self._state_lock:
                self._done_seq = seq
                self._anchor_xy = (x, y)

            if insight.is_skip or not insight.text.strip():
                self._card_shown = False
                self.tooltip.fade_out()
            else:
                self._card_shown = True
                self.tooltip.set_insight(insight)
        finally:
            self._worker_sem.release()

    def run(self) -> None:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        mutex = kernel32.CreateMutexW(None, False, "Local\\GlintSingleInstanceMutex")
        if mutex and ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(mutex)
            print("Glint is already running in the background.", flush=True)
            return

        threading.Thread(target=self.analyzer.warmup, name="glint-warmup", daemon=True).start()
        self._hotkeys.start()
        active_keys = self._hotkeys.registered + [f"{s} (hook)" for s in self._hotkeys.hook_registered]
        reg = ", ".join(active_keys) if active_keys else "none"

        print(f"Glint is running ({self.config.model}).", flush=True)
        print(f"  Shortcuts active: {reg}  (ON/OFF: {self.config.toggle_hotkey} or ctrl+shift+space | Pin card: {self.config.pin_hotkey})", flush=True)
        print("  Press Ctrl+C in this terminal to stop.", flush=True)
        try:
            self.tooltip.run()
        except KeyboardInterrupt:
            pass
        finally:
            self._hotkeys.stop()
            if mutex:
                kernel32.CloseHandle(mutex)
