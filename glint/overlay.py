"""Native Win32 per-pixel alpha Soft Pearl macOS popover with uncut multi-line flow, fast typewriter, and shortcut toasts."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path
import queue
import time
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from glint.ai import HoverInsight
from glint.capture import enable_dpi_awareness, get_cursor_pos, get_monitor_bounds_at

WS_POPUP = 0x80000000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SW_SHOWNOACTIVATE = 4
SW_HIDE = 0

ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
DIB_RGB_COLORS = 0
BI_RGB = 0
WDA_EXCLUDEFROMCAPTURE = 0x00000011
PM_REMOVE = 0x0001
WM_QUIT = 0x0012

# Soft Pearl macOS palette — frosted warm alabaster/stone (zero background bleed)
PEARL_TOP = (246, 245, 241, 251)
PEARL_BOT = (238, 236, 231, 253)
PEARL_INNER_HIGHLIGHT = (255, 255, 255, 238)
PEARL_OUTER_BORDER = (34, 40, 52, 44)
INK_LEAD = (18, 22, 31, 255)
INK_BODY = (50, 58, 72, 255)
CARET_INK = (108, 120, 138, 215)
DOT_ACTIVE = (94, 104, 120, 235)
DOT_DIM = (182, 188, 198, 215)


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte),
        ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte),
        ("AlphaFormat", ctypes.c_byte),
    ]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", _BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


_WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", _WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


def _get_dpi_scale() -> float:
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        if dpi >= 96:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0


def _load_font(filename: str, px: int) -> ImageFont.FreeTypeFont:
    font_path = Path(r"C:\Windows\Fonts") / filename
    if font_path.is_file():
        return ImageFont.truetype(str(font_path), px)
    return ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", px)


def _make_pearl_backdrop(width: int, height: int, radius: int) -> Image.Image:
    strip = Image.new("RGBA", (1, height))
    px = strip.load()
    h_denom = max(1, height - 1)
    for y in range(height):
        t = y / h_denom
        r = int(PEARL_TOP[0] + (PEARL_BOT[0] - PEARL_TOP[0]) * t)
        g = int(PEARL_TOP[1] + (PEARL_BOT[1] - PEARL_TOP[1]) * t)
        b = int(PEARL_TOP[2] + (PEARL_BOT[2] - PEARL_TOP[2]) * t)
        a = int(PEARL_TOP[3] + (PEARL_BOT[3] - PEARL_TOP[3]) * t)
        px[0, y] = (r, g, b, a)
    grad = strip.resize((width, height), Image.Resampling.NEAREST)

    mask = Image.new("L", (width, height), 0)
    dm = ImageDraw.Draw(mask)
    dm.rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=255)

    card = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    card.paste(grad, (0, 0), mask)

    rim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rim)
    dr.rounded_rectangle((2, 2, width - 3, height - 3), radius=max(2, radius - 2), outline=PEARL_INNER_HIGHLIGHT, width=2)
    dr.rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, outline=PEARL_OUTER_BORDER, width=2)
    return Image.alpha_composite(card, rim)


def _split_long_token(
    draw: ImageDraw.ImageDraw,
    token: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """Split an oversized single token across chunks without losing any characters."""
    chunks: list[str] = []
    rem = token
    while rem:
        if draw.textlength(rem, font=font) <= max_width or len(rem) <= 4:
            chunks.append(rem)
            break
        lo, hi = 1, len(rem)
        best = 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if draw.textlength(rem[:mid], font=font) <= max_width:
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1
        chunks.append(rem[:best])
        rem = rem[best:]
    return chunks


def _layout_inline_tokens(
    draw: ImageDraw.ImageDraw,
    lead: str,
    body: str,
    font_lead: ImageFont.FreeTypeFont,
    font_body: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int = 28,
) -> list[list[tuple[str, bool, int]]]:
    """Flow bold `lead` + regular `body` across up to 28 lines with zero mid-sentence truncation."""
    tokens: list[tuple[str, bool]] = []
    if lead:
        lead_words = lead.split(" ")
        for idx, w in enumerate(lead_words):
            suffix = " " if idx < len(lead_words) - 1 else ""
            tokens.append((w + suffix, True))
    if body:
        leading_space = " " if body.startswith(" ") else ""
        body_words = body.strip().split(" ")
        for idx, w in enumerate(body_words):
            if not w:
                continue
            prefix = leading_space if idx == 0 else ""
            suffix = " " if idx < len(body_words) - 1 else ""
            tokens.append((prefix + w + suffix, False))

    lines: list[list[tuple[str, bool, int]]] = []
    cur_line: list[tuple[str, bool, int]] = []
    cur_w = 0

    for text, is_bold in tokens:
        font = font_lead if is_bold else font_body
        check_text = text.lstrip(" ") if not cur_line else text
        w = int(round(draw.textlength(check_text, font=font)))

        if cur_line and cur_w + w > max_width:
            lines.append(cur_line)
            if len(lines) >= max_lines:
                break
            cur_line = []
            cur_w = 0
            check_text = text.lstrip(" ")
            w = int(round(draw.textlength(check_text, font=font)))

        if not cur_line and w > max_width:
            for part in _split_long_token(draw, check_text, font, max_width):
                pw = int(round(draw.textlength(part, font=font)))
                if cur_line:
                    lines.append(cur_line)
                    if len(lines) >= max_lines:
                        break
                cur_line = [(part, is_bold, pw)]
                cur_w = pw
            if len(lines) >= max_lines:
                break
            continue

        cur_line.append((check_text, is_bold, w))
        cur_w += w

    if cur_line and len(lines) < max_lines:
        lines.append(cur_line)
    return lines


class _PearlRenderer:
    """Renders an anti-aliased Soft Pearl macOS micro-popover with uncut multi-line support."""

    def __init__(self, scale: float) -> None:
        self.scale = scale
        self.ss = 2
        s = scale * self.ss
        self.font_lead = _load_font("seguisb.ttf", max(12, int(round(12.6 * s))))
        self.font_body = _load_font("segoeui.ttf", max(12, int(round(12.6 * s))))
        self.shadow_pad = int(round(20 * scale))

    def _make_shadow_canvas(
        self,
        total_w: int,
        total_h: int,
        card_w: int,
        card_h: int,
        radius_1x: int,
    ) -> Image.Image:
        sp = self.shadow_pad
        canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))

        amb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        d_amb = ImageDraw.Draw(amb)
        amb_dy = max(2, int(round(5.5 * self.scale)))
        d_amb.rounded_rectangle(
            (sp, sp + amb_dy, sp + card_w - 1, sp + card_h - 1 + amb_dy),
            radius=radius_1x,
            fill=(15, 20, 30, 34),
        )
        amb = amb.filter(ImageFilter.GaussianBlur(radius=max(5, int(round(10 * self.scale)))))
        canvas.alpha_composite(amb)

        con = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        d_con = ImageDraw.Draw(con)
        con_dy = max(1, int(round(1.5 * self.scale)))
        d_con.rounded_rectangle(
            (sp, sp + con_dy, sp + card_w - 1, sp + card_h - 1 + con_dy),
            radius=radius_1x,
            fill=(15, 20, 30, 28),
        )
        con = con.filter(ImageFilter.GaussianBlur(radius=max(1.5, 2.4 * self.scale)))
        canvas.alpha_composite(con)
        return canvas

    def render_thinking(self, dot_phase: int = 0) -> tuple[Image.Image, int, int, int]:
        sp = self.shadow_pad
        card_w = max(44, int(round(50 * self.scale)))
        card_h = max(24, int(round(27 * self.scale)))
        radius_1x = card_h // 2
        total_w = card_w + sp * 2
        total_h = card_h + sp * 2

        canvas = self._make_shadow_canvas(total_w, total_h, card_w, card_h, radius_1x)
        cw_ss, ch_ss = card_w * self.ss, card_h * self.ss
        card_ss = _make_pearl_backdrop(cw_ss, ch_ss, radius_1x * self.ss)

        fg = Image.new("RGBA", (cw_ss, ch_ss), (0, 0, 0, 0))
        df = ImageDraw.Draw(fg)
        s = self.scale * self.ss
        dot_r = max(2, int(round(2.3 * s)))
        dot_sp = int(round(9.5 * s))
        start_x = cw_ss // 2 - dot_sp
        cy = ch_ss // 2
        active = dot_phase % 3
        for idx in range(3):
            col = DOT_ACTIVE if idx == active else DOT_DIM
            cx = start_x + idx * dot_sp
            df.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=col)

        card_ss = Image.alpha_composite(card_ss, fg)
        card_1x = card_ss.resize((card_w, card_h), Image.Resampling.LANCZOS)
        canvas.alpha_composite(card_1x, (sp, sp))
        return canvas, card_w, card_h, sp

    def render_toast(self, label: str) -> tuple[Image.Image, int, int, int]:
        """Render a compact Soft Pearl status capsule (e.g. 'Glint · Off' or 'Pinned')."""
        s = self.scale * self.ss
        pad_x = int(round(12 * s))
        pad_y = int(round(6.5 * s))
        probe = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        dp = ImageDraw.Draw(probe)
        tw = int(round(dp.textlength(label, font=self.font_lead)))
        line_h = int(round(16.5 * s))

        cw_ss = tw + pad_x * 2
        ch_ss = line_h + pad_y * 2
        card_w = max(1, int(round(cw_ss / self.ss)))
        card_h = max(1, int(round(ch_ss / self.ss)))
        radius_1x = card_h // 2
        sp = self.shadow_pad

        canvas = self._make_shadow_canvas(card_w + sp * 2, card_h + sp * 2, card_w, card_h, radius_1x)
        card_ss = _make_pearl_backdrop(card_w * self.ss, card_h * self.ss, radius_1x * self.ss)
        fg = Image.new("RGBA", (card_w * self.ss, card_h * self.ss), (0, 0, 0, 0))
        df = ImageDraw.Draw(fg)
        df.text((pad_x, pad_y), label, font=self.font_lead, fill=INK_LEAD)

        card_ss = Image.alpha_composite(card_ss, fg)
        card_1x = card_ss.resize((card_w, card_h), Image.Resampling.LANCZOS)
        canvas.alpha_composite(card_1x, (sp, sp))
        return canvas, card_w, card_h, sp

    def render_insight(
        self,
        insight: HoverInsight,
        revealed_chars: int | None = None,
        show_caret: bool = False,
    ) -> tuple[Image.Image, int, int, int]:
        s = self.scale * self.ss
        pad_x = int(round(14 * s))
        pad_y = int(round(10 * s))
        max_content_w = int(round(385 * s))
        min_content_w = int(round(72 * s))
        line_h = int(round(18.5 * s))

        lead, body = insight.lead_and_body
        probe = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        dprobe = ImageDraw.Draw(probe)

        lines = _layout_inline_tokens(
            dprobe,
            lead,
            body,
            self.font_lead,
            self.font_body,
            max_content_w,
            max_lines=28,
        )
        if not lines:
            return self.render_thinking(0)

        measured_max_w = 0
        for ln in lines:
            line_w = 0
            for idx, (tok, is_bold, w) in enumerate(ln):
                if idx == len(ln) - 1:
                    f = self.font_lead if is_bold else self.font_body
                    line_w += int(round(dprobe.textlength(tok.rstrip(" "), font=f)))
                else:
                    line_w += w
            if line_w > measured_max_w:
                measured_max_w = line_w

        content_w = max(min_content_w, min(max_content_w, measured_max_w + int(round(4 * s))))
        card_w_ss = content_w + pad_x * 2
        card_h_ss = pad_y * 2 + len(lines) * line_h

        card_w = max(1, int(round(card_w_ss / self.ss)))
        card_h = max(1, int(round(card_h_ss / self.ss)))
        sp = self.shadow_pad
        total_w = card_w + sp * 2
        total_h = card_h + sp * 2
        radius_1x = max(8, int(round((13.0 if len(lines) == 1 else 12.0) * self.scale)))

        canvas = self._make_shadow_canvas(total_w, total_h, card_w, card_h, radius_1x)
        cw_ss, ch_ss = card_w * self.ss, card_h * self.ss
        card_ss = _make_pearl_backdrop(cw_ss, ch_ss, radius_1x * self.ss)

        fg = Image.new("RGBA", (cw_ss, ch_ss), (0, 0, 0, 0))
        df = ImageDraw.Draw(fg)

        remaining = None if revealed_chars is None else max(0, revealed_chars)
        y = pad_y
        caret_x = pad_x
        caret_y = y

        for ln in lines:
            x = pad_x
            if remaining is not None and remaining <= 0:
                break
            for tok, is_bold, _w in ln:
                font = self.font_lead if is_bold else self.font_body
                color = INK_LEAD if is_bold else INK_BODY
                if remaining is None:
                    shown = tok
                else:
                    if remaining <= 0:
                        break
                    shown = tok[:remaining]
                    remaining -= len(tok)
                if shown:
                    df.text((x, y), shown, font=font, fill=color)
                    adv = int(round(df.textlength(shown, font=font)))
                    x += adv
                    caret_x = x + int(round(1.5 * s))
                    caret_y = y
            y += line_h

        if show_caret:
            caret_w = max(2, int(round(1.5 * s)))
            caret_h = int(round(13.5 * s))
            cy_top = caret_y + int(round(2.3 * s))
            df.rounded_rectangle(
                (caret_x, cy_top, caret_x + caret_w, cy_top + caret_h),
                radius=1,
                fill=CARET_INK,
            )

        card_ss = Image.alpha_composite(card_ss, fg)
        card_1x = card_ss.resize((card_w, card_h), Image.Resampling.LANCZOS)
        canvas.alpha_composite(card_1x, (sp, sp))
        return canvas, card_w, card_h, sp


class CursorTooltip:
    """Pure Win32 per-pixel alpha, click-through Soft Pearl macOS micro-popover."""

    def __init__(self, on_cursor_tick: Callable[[int, int], None] | None = None) -> None:
        enable_dpi_awareness()
        self._queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._on_cursor_tick = on_cursor_tick
        self._scale = _get_dpi_scale()
        self._renderer = _PearlRenderer(self._scale)

        self._user32 = ctypes.windll.user32
        self._gdi32 = ctypes.windll.gdi32
        self._kernel32 = ctypes.windll.kernel32
        self._setup_win32_signatures()

        self._wndproc = _WNDPROC(self._window_proc)
        self._hwnd = self._create_window()

        self._running = False
        self._enabled = True
        self._pinned = False
        self._visible = False
        self._mode = "hidden"  # "hidden" | "thinking" | "insight" | "toast"
        self._toast_expire_ts = 0.0

        self._surf_w = 1
        self._surf_h = 1
        self._card_w = 60
        self._card_h = 30
        self._shadow_pad = self._renderer.shadow_pad
        self._cur_x = 0.0
        self._cur_y = 0.0
        self._has_pos = False
        self._cur_alpha = 0.0
        self._target_alpha = 0.0
        self._bgra_bytes: bytes | None = None

        self._active_insight: HoverInsight | None = None
        self._revealed_chars: float = 0.0
        self._last_anim_ts: float = time.monotonic()
        self._last_redraw_ts: float = 0.0
        self._dot_phase: int = 0
        self._base_chars_per_sec: float = 240.0

    def _setup_win32_signatures(self) -> None:
        u = self._user32
        g = self._gdi32
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DefWindowProcW.restype = ctypes.c_ssize_t
        u.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
        ]
        u.CreateWindowExW.restype = wintypes.HWND
        u.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        u.SetWindowPos.restype = wintypes.BOOL
        u.UpdateLayeredWindow.argtypes = [
            wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
            ctypes.POINTER(_SIZE), wintypes.HDC, ctypes.POINTER(wintypes.POINT),
            wintypes.COLORREF, ctypes.POINTER(_BLENDFUNCTION), wintypes.DWORD,
        ]
        u.UpdateLayeredWindow.restype = wintypes.BOOL
        u.GetDC.argtypes = [wintypes.HWND]
        u.GetDC.restype = wintypes.HDC
        u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        u.ReleaseDC.restype = ctypes.c_int
        u.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
        u.SetWindowDisplayAffinity.restype = wintypes.BOOL
        g.CreateCompatibleDC.argtypes = [wintypes.HDC]
        g.CreateCompatibleDC.restype = wintypes.HDC
        g.DeleteDC.argtypes = [wintypes.HDC]
        g.DeleteDC.restype = wintypes.BOOL
        g.CreateDIBSection.argtypes = [
            wintypes.HDC, ctypes.POINTER(_BITMAPINFO), wintypes.UINT,
            ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
        ]
        g.CreateDIBSection.restype = wintypes.HBITMAP
        g.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
        g.SelectObject.restype = wintypes.HGDIOBJ
        g.DeleteObject.argtypes = [wintypes.HGDIOBJ]
        g.DeleteObject.restype = wintypes.BOOL

    def _window_proc(self, hwnd, msg, wparam, lparam):
        return self._user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _create_window(self) -> int:
        hinst = self._kernel32.GetModuleHandleW(None)
        cls_name = f"GlintPearlWindow_{id(self)}"

        wc = _WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(_WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        self._user32.RegisterClassExW(ctypes.byref(wc))

        ex_style = (
            WS_EX_LAYERED
            | WS_EX_TRANSPARENT
            | WS_EX_NOACTIVATE
            | WS_EX_TOOLWINDOW
            | WS_EX_TOPMOST
        )
        hwnd = self._user32.CreateWindowExW(
            ex_style,
            cls_name,
            "Glint",
            WS_POPUP,
            0,
            0,
            1,
            1,
            None,
            None,
            hinst,
            None,
        )
        if not hwnd:
            raise RuntimeError("Failed to create native Glint overlay window")

        try:
            self._user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
        except Exception:
            pass
        return hwnd

    def show_thinking(self) -> None:
        self._queue.put(("thinking", None))

    def set_insight(self, insight: HoverInsight) -> None:
        self._queue.put(("insight", insight))

    def fade_out(self) -> None:
        self._queue.put(("hide", None))

    def set_enabled(self, enabled: bool) -> None:
        self._queue.put(("enabled", enabled))

    def set_pinned(self, pinned: bool) -> None:
        self._queue.put(("pinned", pinned))

    def show_toast(self, message: str, duration_s: float = 0.95) -> None:
        self._queue.put(("toast", (message, duration_s)))

    def stop(self) -> None:
        self._queue.put(("stop", None))

    def _compute_target_pos(self, cx: int, cy: int) -> tuple[float, float]:
        ml, mt, mr, mb = get_monitor_bounds_at(cx, cy)
        off_x = int(round(16 * self._scale))
        off_y = int(round(20 * self._scale))
        margin = int(round(10 * self._scale))

        card_x = cx + off_x
        card_y = cy + off_y

        if card_x + self._card_w > mr - margin:
            card_x = cx - self._card_w - int(round(14 * self._scale))
        if card_y + self._card_h > mb - margin:
            card_y = cy - self._card_h - int(round(14 * self._scale))

        card_x = max(ml + margin, min(card_x, mr - self._card_w - margin))
        card_y = max(mt + margin, min(card_y, mb - self._card_h - margin))
        return float(card_x - self._shadow_pad), float(card_y - self._shadow_pad)

    def _upload_surface(self, bgra_bytes: bytes, w: int, h: int, x: int, y: int, alpha: int) -> None:
        screen_dc = self._user32.GetDC(None)
        mem_dc = self._gdi32.CreateCompatibleDC(screen_dc)
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB

        bits = ctypes.c_void_p()
        hbmp = self._gdi32.CreateDIBSection(
            screen_dc,
            ctypes.byref(bmi),
            DIB_RGB_COLORS,
            ctypes.byref(bits),
            None,
            0,
        )
        old_bmp = self._gdi32.SelectObject(mem_dc, hbmp)
        try:
            ctypes.memmove(bits, bgra_bytes, len(bgra_bytes))
            pt_dst = wintypes.POINT(x, y)
            pt_src = wintypes.POINT(0, 0)
            sz = _SIZE(w, h)
            blend = _BLENDFUNCTION(AC_SRC_OVER, 0, max(0, min(255, alpha)), AC_SRC_ALPHA)
            self._user32.UpdateLayeredWindow(
                self._hwnd,
                screen_dc,
                ctypes.byref(pt_dst),
                ctypes.byref(sz),
                mem_dc,
                ctypes.byref(pt_src),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            )
        finally:
            self._gdi32.SelectObject(mem_dc, old_bmp)
            self._gdi32.DeleteObject(hbmp)
            self._gdi32.DeleteDC(mem_dc)
            self._user32.ReleaseDC(None, screen_dc)

    def _update_alpha_and_pos(self, x: int, y: int, alpha: int) -> None:
        pt_dst = wintypes.POINT(x, y)
        blend = _BLENDFUNCTION(AC_SRC_OVER, 0, max(0, min(255, alpha)), AC_SRC_ALPHA)
        self._user32.UpdateLayeredWindow(
            self._hwnd,
            None,
            ctypes.byref(pt_dst),
            None,
            None,
            None,
            0,
            ctypes.byref(blend),
            ULW_ALPHA,
        )

    def _push_rgba(self, rgba: Image.Image, card_w: int, card_h: int, sp: int, force_show: bool = False) -> None:
        premul = rgba.convert("RGBa")
        bgra = premul.tobytes("raw", "BGRa")
        self._bgra_bytes = bgra
        self._surf_w, self._surf_h = rgba.size
        self._card_w = card_w
        self._card_h = card_h
        self._shadow_pad = sp
        self._last_redraw_ts = time.monotonic()

        if not self._pinned or not self._has_pos:
            cx, cy = get_cursor_pos()
            tx, ty = self._compute_target_pos(cx, cy)
            if not self._visible or not self._has_pos:
                self._cur_x, self._cur_y = tx, ty
                self._has_pos = True

        if self._enabled or force_show:
            self._target_alpha = 255.0
            if not self._visible:
                self._cur_alpha = 60.0
                self._upload_surface(
                    bgra,
                    self._surf_w,
                    self._surf_h,
                    int(round(self._cur_x)),
                    int(round(self._cur_y)),
                    int(self._cur_alpha),
                )
                self._user32.ShowWindow(self._hwnd, SW_SHOWNOACTIVATE)
                self._visible = True
            else:
                self._upload_surface(
                    bgra,
                    self._surf_w,
                    self._surf_h,
                    int(round(self._cur_x)),
                    int(round(self._cur_y)),
                    int(round(self._cur_alpha)),
                )

    def _render_current(self) -> None:
        if self._mode == "thinking":
            rgba, cw, ch, sp = self._renderer.render_thinking(self._dot_phase)
            self._push_rgba(rgba, cw, ch, sp)
            return
        if self._mode == "insight" and self._active_insight is not None:
            ins = self._active_insight
            lead, body = ins.lead_and_body
            total_len = len(lead) + len(body)
            rev = int(self._revealed_chars)
            is_typing = total_len > 0 and (rev < total_len or not ins.is_final)
            rgba, cw, ch, sp = self._renderer.render_insight(
                ins,
                revealed_chars=rev if total_len > 0 else None,
                show_caret=is_typing,
            )
            self._push_rgba(rgba, cw, ch, sp)

    def _apply_thinking(self) -> None:
        if not self._enabled or self._pinned:
            return
        self._mode = "thinking"
        self._active_insight = None
        self._dot_phase = 0
        self._last_anim_ts = time.monotonic()
        self._render_current()

    def _apply_toast(self, label: str, duration_s: float) -> None:
        self._mode = "toast"
        self._toast_expire_ts = time.monotonic() + duration_s
        rgba, cw, ch, sp = self._renderer.render_toast(label)
        self._push_rgba(rgba, cw, ch, sp, force_show=True)

    def _apply_insight(self, insight: HoverInsight) -> None:
        if not self._enabled:
            return
        if insight.is_skip or not insight.text.strip():
            if not self._pinned:
                self._mode = "hidden"
                self._active_insight = None
                self._target_alpha = 0.0
            return

        prev = self._active_insight
        new_text = insight.text.strip()
        prev_text = prev.text.strip() if prev else ""

        is_continuation = (
            self._mode == "insight"
            and prev is not None
            and prev_text
            and new_text.startswith(prev_text[: min(len(prev_text), 14)])
        )
        self._mode = "insight"
        self._active_insight = insight
        lead, body = insight.lead_and_body
        total_len = len(lead) + len(body)

        if not is_continuation:
            self._revealed_chars = min(float(total_len), 4.0)
        else:
            self._revealed_chars = min(self._revealed_chars, float(total_len))
        self._last_anim_ts = time.monotonic()
        self._render_current()

    def _step_animations(self) -> None:
        if not self._visible:
            return
        now = time.monotonic()
        dt = min(0.05, max(0.0, now - self._last_anim_ts))
        self._last_anim_ts = now

        if self._mode == "toast":
            if now >= self._toast_expire_ts:
                self._mode = "hidden"
                self._target_alpha = 0.0
            return

        if self._target_alpha == 0.0:
            return

        if self._mode == "thinking":
            if (now - self._last_redraw_ts) >= 0.20:
                self._dot_phase = (self._dot_phase + 1) % 3
                self._render_current()
            return

        if self._mode == "insight" and self._active_insight is not None:
            lead, body = self._active_insight.lead_and_body
            total_len = len(lead) + len(body)
            if total_len > 0 and self._revealed_chars < total_len:
                prev_int = int(self._revealed_chars)
                lag = total_len - self._revealed_chars
                # Adaptive speed: smooth typewriter feel that accelerates gracefully on long solutions
                speed = max(self._base_chars_per_sec, lag * 9.0)
                self._revealed_chars = min(float(total_len), self._revealed_chars + speed * dt)
                new_int = int(self._revealed_chars)
                if new_int != prev_int and ((now - self._last_redraw_ts) >= 0.018 or new_int >= total_len):
                    self._render_current()

    def _drain_queue(self) -> None:
        try:
            while True:
                action, payload = self._queue.get_nowait()
                if action == "thinking":
                    self._apply_thinking()
                elif action == "insight":
                    self._apply_insight(payload)
                elif action == "toast":
                    label, dur = payload
                    self._apply_toast(label, dur)
                elif action == "pinned":
                    self._pinned = bool(payload)
                elif action == "hide":
                    if not self._pinned and self._mode != "toast":
                        self._mode = "hidden"
                        self._target_alpha = 0.0
                elif action == "enabled":
                    self._enabled = bool(payload)
                    if not self._enabled:
                        self._pinned = False
                        if self._mode != "toast":
                            self._mode = "hidden"
                            self._target_alpha = 0.0
                elif action == "stop":
                    self._running = False
        except queue.Empty:
            pass

    def _step_frame(self) -> None:
        self._drain_queue()
        self._step_animations()
        cx, cy = get_cursor_pos()

        if self._visible:
            moved = False
            if not self._pinned:
                tx, ty = self._compute_target_pos(cx, cy)
                dx = tx - self._cur_x
                dy = ty - self._cur_y
                if abs(dx) < 0.5 and abs(dy) < 0.5:
                    self._cur_x, self._cur_y = tx, ty
                else:
                    self._cur_x += dx * 0.56
                    self._cur_y += dy * 0.56
                    moved = True

            da = self._target_alpha - self._cur_alpha
            alpha_changed = abs(da) >= 1.5
            if alpha_changed:
                rate = 0.36 if self._target_alpha == 0.0 else 0.32
                self._cur_alpha += da * rate
            else:
                self._cur_alpha = self._target_alpha

            if self._target_alpha == 0.0 and self._cur_alpha <= 4.0:
                self._user32.ShowWindow(self._hwnd, SW_HIDE)
                self._visible = False
                self._has_pos = False
                self._cur_alpha = 0.0
            elif alpha_changed:
                self._update_alpha_and_pos(
                    int(round(self._cur_x)),
                    int(round(self._cur_y)),
                    int(round(self._cur_alpha)),
                )
            elif moved:
                self._user32.SetWindowPos(
                    self._hwnd,
                    wintypes.HWND(HWND_TOPMOST),
                    int(round(self._cur_x)),
                    int(round(self._cur_y)),
                    0,
                    0,
                    SWP_NOSIZE | SWP_NOACTIVATE,
                )

        if self._enabled and not self._pinned and self._on_cursor_tick is not None:
            self._on_cursor_tick(cx, cy)

    def run(self) -> None:
        self._running = True
        winmm = None
        try:
            winmm = ctypes.windll.winmm
            winmm.timeBeginPeriod(1)
        except Exception:
            winmm = None

        msg = wintypes.MSG()
        frame_dt = 1.0 / 120.0
        try:
            while self._running:
                t0 = time.perf_counter()
                while self._user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
                    if msg.message == WM_QUIT:
                        self._running = False
                        break
                    self._user32.TranslateMessage(ctypes.byref(msg))
                    self._user32.DispatchMessageW(ctypes.byref(msg))
                if not self._running:
                    break
                self._step_frame()
                elapsed = time.perf_counter() - t0
                sleep_s = frame_dt - elapsed
                if sleep_s > 0.0005:
                    time.sleep(sleep_s)
        finally:
            if winmm is not None:
                try:
                    winmm.timeEndPeriod(1)
                except Exception:
                    pass
            if self._hwnd:
                self._user32.DestroyWindow(self._hwnd)
                self._hwnd = 0
