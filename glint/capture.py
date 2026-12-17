"""DPI-aware full-screen + exact-line dual capture for instant screen-wide understanding."""
from __future__ import annotations

import asyncio
import ctypes
from ctypes import wintypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageGrab
import uiautomation as auto

_DPI_INITIALIZED = False

_VALUE_CONTROL_TYPES = frozenset({
    "Edit",
    "ComboBox",
    "Hyperlink",
    "Slider",
    "ProgressBar",
    "Spinner",
})

_GENERIC_CONTAINERS = frozenset({
    "",
    "Pane",
    "Window",
    "Group",
    "Custom",
    "Document",
})

MONITOR_DEFAULTTONEAREST = 2


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def enable_dpi_awareness() -> None:
    global _DPI_INITIALIZED
    if _DPI_INITIALIZED:
        return
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
    _DPI_INITIALIZED = True


def get_cursor_pos() -> tuple[int, int]:
    enable_dpi_awareness()
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def get_virtual_screen_bounds() -> tuple[int, int, int, int]:
    enable_dpi_awareness()
    user32 = ctypes.windll.user32
    vx = user32.GetSystemMetrics(76)
    vy = user32.GetSystemMetrics(77)
    vw = user32.GetSystemMetrics(78)
    vh = user32.GetSystemMetrics(79)
    return vx, vy, vx + vw, vy + vh


def get_monitor_bounds_at(x: int, y: int) -> tuple[int, int, int, int]:
    """Return physical (left, top, right, bottom) of the monitor containing (x, y)."""
    enable_dpi_awareness()
    user32 = ctypes.windll.user32
    pt = wintypes.POINT(x, y)
    hmon = user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
    if hmon:
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcMonitor
            return r.left, r.top, r.right, r.bottom
    return get_virtual_screen_bounds()


def _process_name_from_pid(pid: int) -> str:
    if not pid:
        return ""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(512)
        buf = ctypes.create_unicode_buffer(size.value)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return Path(buf.value).name
    except Exception:
        pass
    finally:
        kernel32.CloseHandle(handle)
    return ""


def get_window_at_point(x: int, y: int) -> tuple[str, str]:
    enable_dpi_awareness()
    user32 = ctypes.windll.user32
    pt = wintypes.POINT(x, y)
    hwnd = user32.WindowFromPoint(pt)
    if not hwnd:
        hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return "", ""

    GA_ROOT = 2
    root_hwnd = user32.GetAncestor(hwnd, GA_ROOT) or hwnd

    length = user32.GetWindowTextLengthW(root_hwnd)
    title = ""
    if length > 0:
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(root_hwnd, buf, length + 1)
        title = buf.value.strip()

    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(root_hwnd, ctypes.byref(pid))
    proc = _process_name_from_pid(pid.value)
    return title, proc


@dataclass(slots=True)
class UiaInfo:
    control_type: str = ""
    localized_type: str = ""
    name: str = ""
    value: str = ""
    help_text: str = ""
    rect: Optional[tuple[int, int, int, int]] = None
    ancestors: list[str] = field(default_factory=list)

    def is_tight_control(self) -> bool:
        if self.control_type in _GENERIC_CONTAINERS:
            return False
        if not (self.name.strip() or self.value.strip() or self.help_text.strip()):
            return False
        if self.rect is not None:
            w = self.rect[2] - self.rect[0]
            h = self.rect[3] - self.rect[1]
            if w > 620 or h > 180 or w <= 0 or h <= 0:
                return False
        return True


def inspect_uia(x: int, y: int) -> UiaInfo:
    enable_dpi_awareness()
    info = UiaInfo()
    try:
        with auto.UIAutomationInitializerInThread():
            auto.SetGlobalSearchTimeout(0.06)
            ctrl = auto.ControlFromPoint(x, y)
            if not ctrl:
                return info

            info.control_type = (ctrl.ControlTypeName or "").replace("Control", "")
            info.localized_type = ctrl.LocalizedControlType or ""
            info.name = (ctrl.Name or "").strip()[:220]
            info.help_text = (ctrl.HelpText or "").strip()[:200]

            try:
                r = ctrl.BoundingRectangle
                info.rect = (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass

            if info.control_type in _VALUE_CONTROL_TYPES:
                try:
                    val = ctrl.GetValuePattern().Value
                    if val:
                        info.value = str(val).strip()[:220]
                except Exception:
                    pass
    except Exception:
        pass
    return info


@dataclass(slots=True)
class FastProbe:
    x: int
    y: int
    window_title: str
    app_name: str
    uia: UiaInfo

    def element_cache_key(self) -> Optional[str]:
        if self.uia.is_tight_control():
            return "|".join((
                self.app_name.lower(),
                self.window_title[:70],
                self.uia.control_type,
                self.uia.name[:100],
                self.uia.value[:60],
                str(self.uia.rect),
            ))
        # Spatial line-band cache (~32x20px cell) so re-hovering the same line/question is instant & saves RPM
        return f"pos|{self.app_name.lower()}|{self.window_title[:70]}|{self.x // 32}|{self.y // 20}"


def probe_fast(x: int, y: int) -> FastProbe:
    window_title, app_name = get_window_at_point(x, y)
    uia = inspect_uia(x, y)
    return FastProbe(x=x, y=y, window_title=window_title, app_name=app_name, uia=uia)


def _grab_region_bitblt(left: int, top: int, width: int, height: int) -> Image.Image:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    SRCCOPY = 0x00CC0020
    BI_RGB = 0
    DIB_RGB_COLORS = 0

    class BITMAPINFOHEADER(ctypes.Structure):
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

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    hdc_screen = user32.GetDC(None)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, width, height)
    old_bmp = gdi32.SelectObject(hdc_mem, hbmp)
    try:
        gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_screen, left, top, SRCCOPY)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        buf = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(hdc_mem, hbmp, 0, height, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
        return Image.frombuffer("RGB", (width, height), buf.raw, "raw", "BGRX", 0, 1).copy()
    finally:
        gdi32.SelectObject(hdc_mem, old_bmp)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(None, hdc_screen)


def _draw_reticle(draw: ImageDraw.ImageDraw, rx: int, ry: int, r: int = 11, line_guides: int = 0) -> None:
    color = "#e11d48"
    draw.ellipse((rx - r, ry - r, rx + r, ry + r), outline=color, width=2)
    draw.line((rx - r - 8, ry, rx - r - 2, ry), fill=color, width=2)
    draw.line((rx + r + 2, ry, rx + r + 8, ry), fill=color, width=2)
    draw.line((rx, ry - r - 8, rx, ry - r - 2), fill=color, width=2)
    draw.line((rx, ry + r + 2, rx, ry + r + 8), fill=color, width=2)
    if line_guides > 0:
        # Left & right edge ticks pointing straight along the exact hovered text line
        draw.line((0, ry, 18, ry), fill=color, width=3)
        draw.line((line_guides - 18, ry, line_guides, ry), fill=color, width=3)


def capture_screen_and_line(
    x: int,
    y: int,
) -> tuple[Image.Image, Image.Image, tuple[int, int, int, int], tuple[int, int]]:
    """Capture the ENTIRE active monitor (full screen context) + a crisp close-up of the EXACT hovered line."""
    enable_dpi_awareness()
    ml, mt, mr, mb = get_monitor_bounds_at(x, y)
    mw = max(1, mr - ml)
    mh = max(1, mb - mt)
    bbox = (ml, mt, mr, mb)

    try:
        full_screen = _grab_region_bitblt(ml, mt, mw, mh)
    except Exception:
        full_screen = ImageGrab.grab(bbox=bbox, all_screens=True).convert("RGB")

    rel_x = max(0, min(x - ml, full_screen.width - 1))
    rel_y = max(0, min(y - mt, full_screen.height - 1))

    # 1) Top panel: Full active screen scaled to 768px wide (35% fewer image tokens while keeping full context crisp)
    out_w = 768
    screen_h = max(240, int(round(mh * (out_w / mw))))
    sx = out_w / mw
    sy = screen_h / mh
    screen_panel = full_screen.resize((out_w, screen_h), Image.Resampling.BILINEAR)
    d_screen = ImageDraw.Draw(screen_panel)
    _draw_reticle(d_screen, int(round(rel_x * sx)), int(round(rel_y * sy)), r=9)

    # 2) Bottom panel: Wide 1.3x close-up strip of the EXACT line & adjacent lines under the cursor
    zoom = 1.3
    strip_h = 132
    src_w = max(80, min(mw, int(round(out_w / zoom))))
    src_h = max(36, min(mh, int(round(strip_h / zoom))))
    zl = max(0, min(rel_x - src_w // 2, mw - src_w))
    zt = max(0, min(rel_y - src_h // 2, mh - src_h))

    line_crop_raw = full_screen.crop((zl, zt, zl + src_w, zt + src_h))
    line_panel = line_crop_raw.resize((out_w, strip_h), Image.Resampling.BICUBIC)
    d_line = ImageDraw.Draw(line_panel)
    zx = int(round((rel_x - zl) * (out_w / src_w)))
    zy = int(round((rel_y - zt) * (strip_h / src_h)))
    _draw_reticle(d_line, zx, zy, r=13, line_guides=out_w)

    sep_h = 4
    composite = Image.new("RGB", (out_w, screen_h + sep_h + strip_h), (28, 33, 43))
    composite.paste(screen_panel, (0, 0))
    composite.paste(line_panel, (0, screen_h + sep_h))

    return line_crop_raw, composite, bbox, (rel_x, rel_y)


async def _ocr_async(pil_img: Image.Image) -> str:
    from winrt.windows.graphics.imaging import (
        BitmapAlphaMode,
        BitmapPixelFormat,
        SoftwareBitmap,
    )
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        return ""

    rgba = pil_img.convert("RGBA")
    data = rgba.tobytes("raw", "BGRA")
    writer = DataWriter()
    writer.write_bytes(data)
    buf = writer.detach_buffer()
    writer.close()

    bitmap = SoftwareBitmap(
        BitmapPixelFormat.BGRA8,
        pil_img.width,
        pil_img.height,
        BitmapAlphaMode.IGNORE,
    )
    try:
        bitmap.copy_from_buffer(buf)
        result = await engine.recognize_async(bitmap)
        lines = [line.text.strip() for line in result.lines if line.text.strip()]
        return "\n".join(lines)
    finally:
        bitmap.close()


def run_windows_ocr(pil_img: Image.Image) -> str:
    try:
        return asyncio.run(_ocr_async(pil_img))
    except Exception:
        return ""


@dataclass(slots=True)
class HoverContext:
    x: int
    y: int
    window_title: str
    app_name: str
    uia: UiaInfo
    ocr_text: str
    raw_image: Image.Image
    annotated_image: Image.Image
    bbox: tuple[int, int, int, int]
    cursor_in_crop: tuple[int, int]

    def to_prompt_text(self) -> str:
        parts = [f"Active app: {self.app_name or 'unknown'} | Window title: {self.window_title or 'unknown'}"]
        if self.uia.is_tight_control():
            bits = [self.uia.control_type]
            if self.uia.name:
                bits.append(f'label="{self.uia.name}"')
            if self.uia.value and self.uia.value != self.uia.name:
                bits.append(f'value="{self.uia.value}"')
            if self.uia.help_text:
                bits.append(f'tooltip="{self.uia.help_text}"')
            parts.append("Control under cursor: " + ", ".join(bits))
        return "\n".join(parts)


def capture_hover_context(
    x: Optional[int] = None,
    y: Optional[int] = None,
    fast_probe: Optional[FastProbe] = None,
    include_ocr: bool = False,
) -> HoverContext:
    enable_dpi_awareness()
    if fast_probe is not None:
        x, y = fast_probe.x, fast_probe.y
        window_title, app_name, uia = fast_probe.window_title, fast_probe.app_name, fast_probe.uia
    else:
        if x is None or y is None:
            x, y = get_cursor_pos()
        window_title, app_name = get_window_at_point(x, y)
        uia = inspect_uia(x, y)

    raw_line, composite_img, bbox, rel_cursor = capture_screen_and_line(x, y)
    ocr_text = run_windows_ocr(raw_line) if include_ocr else ""

    return HoverContext(
        x=x,
        y=y,
        window_title=window_title,
        app_name=app_name,
        uia=uia,
        ocr_text=ocr_text,
        raw_image=raw_line,
        annotated_image=composite_img,
        bbox=bbox,
        cursor_in_crop=rel_cursor,
    )
