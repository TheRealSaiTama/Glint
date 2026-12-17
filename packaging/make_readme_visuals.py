"""Generate bespoke warm Soft Pearl visual showcase graphics for Glint's README."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS_ASSETS = ROOT / "docs" / "assets"
MARK_PATH = DOCS_ASSETS / "glint-mark.png"


def _font(name: str, px: int) -> ImageFont.FreeTypeFont:
    p = Path(r"C:\Windows\Fonts") / name
    return ImageFont.truetype(str(p if p.is_file() else r"C:\Windows\Fonts\segoeui.ttf"), px)


def _warm_canvas(w: int, h: int, top=(252, 248, 241), bot=(242, 234, 221)) -> Image.Image:
    strip = Image.new("RGBA", (1, h))
    px = strip.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = (
            int(top[0] + (bot[0] - top[0]) * t),
            int(top[1] + (bot[1] - top[1]) * t),
            int(top[2] + (bot[2] - top[2]) * t),
            255,
        )
    return strip.resize((w, h), Image.Resampling.NEAREST)


def _add_glow(base: Image.Image, box: tuple[float, float, float, float], color: tuple[int, int, int, int], blur: int) -> Image.Image:
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(radius=blur))
    return Image.alpha_composite(base, layer)


def _draw_card(
    base: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    fill=(255, 253, 249, 236),
    outline=(176, 146, 114, 72),
    shadow_alpha: int = 34,
    shadow_dy: int = 16,
    shadow_blur: int = 32,
) -> Image.Image:
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((x0, y0 + shadow_dy, x1, y1 + shadow_dy), radius=radius, fill=(58, 38, 20, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    out = Image.alpha_composite(base, sh)

    card = Image.new("RGBA", base.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(card)
    dc.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=3)
    dc.rounded_rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), radius=max(4, radius - 3), outline=(255, 255, 255, 190), width=2)
    return Image.alpha_composite(out, card)


def _draw_cursor(base: Image.Image, x: int, y: int, scale: float = 1.0) -> Image.Image:
    pts = [
        (x, y),
        (x, int(y + 52 * scale)),
        (int(x + 13 * scale), int(y + 39 * scale)),
        (int(x + 24 * scale), int(y + 58 * scale)),
        (int(x + 33 * scale), int(y + 53 * scale)),
        (int(x + 22 * scale), int(y + 34 * scale)),
        (int(x + 38 * scale), int(y + 34 * scale)),
    ]
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Soft white halo + roasted bronze pointer
    for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)]:
        d.polygon([(px + dx, py + dy) for px, py in pts], fill=(255, 252, 246, 255))
    d.polygon(pts, fill=(38, 30, 23, 255))
    return Image.alpha_composite(base, layer)


def _draw_pill(base: Image.Image, x: int, y: int, text: str, font: ImageFont.FreeTypeFont, bg_col, fg_col, pad_x=28, pad_y=12) -> tuple[Image.Image, int]:
    probe = ImageDraw.Draw(base)
    tw = int(round(probe.textlength(text, font=font)))
    bbox = font.getbbox(text)
    th = bbox[3] - bbox[1]
    pw = tw + pad_x * 2
    ph = th + pad_y * 2 + 6
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((x, y, x + pw, y + ph), radius=ph // 2, fill=bg_col, outline=(196, 152, 108, 70), width=2)
    d.text((x + pad_x, y + pad_y - 2), text, font=font, fill=fg_col)
    return Image.alpha_composite(base, layer), pw


def make_hero_banner() -> None:
    W, H = 1600, 620
    SS = 2
    w, h = W * SS, H * SS

    img = _warm_canvas(w, h, top=(252, 248, 241), bot=(243, 234, 220))
    img = _add_glow(img, (w * 0.45, -h * 0.25, w * 1.05, h * 1.15), (235, 162, 102, 76), blur=180)
    img = _add_glow(img, (-w * 0.1, h * 0.25, w * 0.45, h * 1.15), (242, 198, 146, 56), blur=160)

    # Subtle outer rounded editorial border
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    db = ImageDraw.Draw(border)
    db.rounded_rectangle((36, 36, w - 36, h - 36), radius=64, outline=(176, 142, 106, 75), width=4)
    img = Image.alpha_composite(img, border)

    # Left column: Icon + Eyebrow + Big Headline + Subtitle + Stat Pills
    mark = Image.open(MARK_PATH).convert("RGBA").resize((190, 190), Image.Resampling.LANCZOS)
    img.alpha_composite(mark, (130, 130))

    f_eyebrow = _font("seguisb.ttf", 30)
    f_hero = _font("seguisb.ttf", 118)
    f_sub = _font("segoeui.ttf", 40)
    f_chip = _font("seguisb.ttf", 28)

    d = ImageDraw.Draw(img)
    d.text((350, 162), "CURSOR-FIRST THINKING COPILOT", font=f_eyebrow, fill=(184, 89, 30, 255))
    d.text((346, 198), "Glint", font=f_hero, fill=(32, 24, 18, 255))

    d.text((138, 390), "Point anywhere on your screen.", font=_font("seguisb.ttf", 62), fill=(36, 28, 21, 255))
    d.text((138, 472), "Understand everything in a blink.", font=_font("seguisb.ttf", 62), fill=(154, 78, 30, 255))

    d.text((138, 586), "Full-screen + exact cursor-line dual vision streamed into a", font=f_sub, fill=(96, 82, 68, 255))
    d.text((138, 642), "120fps warm Soft Pearl popover. Zero dark-AI clutter.", font=f_sub, fill=(96, 82, 68, 255))

    # Pills along bottom-left
    cx = 138
    for text, bg_c, fg_c in [
        ("Groq qwen3.8-27b", (38, 30, 23, 255), (250, 245, 238, 255)),
        ("Gemini 3.1 Failover", (255, 251, 244, 235), (84, 68, 54, 255)),
        ("Win32 120fps", (255, 251, 244, 235), (84, 68, 54, 255)),
    ]:
        img, pw = _draw_pill(img, cx, 755, text, f_chip, bg_c, fg_c, pad_x=30, pad_y=14)
        cx += pw + 22

    # Subtle bottom-left shortcut caption
    d = ImageDraw.Draw(img)
    d.text((142, 875), "Alt + G  or  Ctrl + Shift + Space  to toggle   ·   Alt + S  to pin card", font=_font("segoeui.ttf", 30), fill=(130, 112, 94, 255))

    # Right column: Live interactive macOS Soft Pearl mockup card!
    # Mock "host screen" mini window behind the popover
    img = _draw_card(img, (1710, 165, 3020, 995), radius=46, fill=(255, 254, 251, 245), outline=(182, 156, 128, 80), shadow_alpha=28, shadow_dy=22, shadow_blur=42)
    d = ImageDraw.Draw(img)
    # Traffic light warm dots
    for idx, col in enumerate([(230, 126, 94, 255), (238, 186, 104, 255), (146, 184, 134, 255)]):
        d.ellipse((1764 + idx * 36, 212, 1786 + idx * 36, 234), fill=col)
    d.text((1895, 206), "pricing-review.md — Workspace", font=_font("segoeui.ttf", 28), fill=(138, 122, 106, 255))
    d.line((1714, 274, 3016, 274), fill=(228, 216, 200, 180), width=2)

    # Fake document lines with warm highlight on the hovered line
    f_doc = _font("segoeui.ttf", 34)
    f_doc_b = _font("seguisb.ttf", 34)
    d.text((1775, 326), "Q4 Unit Economics & Growth Assumptions", font=_font("seguisb.ttf", 40), fill=(42, 34, 27, 255))
    d.text((1775, 398), "Gross margin held at 78.4% across enterprise tiers while", font=f_doc, fill=(104, 92, 80, 255))

    # Highlighted exact line under cursor
    hl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dhl = ImageDraw.Draw(hl)
    dhl.rounded_rectangle((1758, 456, 2948, 524), radius=16, fill=(244, 186, 124, 72), outline=(216, 128, 62, 110), width=2)
    img = Image.alpha_composite(img, hl)
    d = ImageDraw.Draw(img)
    d.text((1775, 466), "CAC payback jumped from 9.2 mo to 16.4 mo at 112% NRR.", font=f_doc_b, fill=(36, 26, 18, 255))
    d.text((1775, 550), "Should we expand outbound sales headcount in Q1?", font=f_doc, fill=(104, 92, 80, 255))

    # Floating Soft Pearl Popover right below cursor
    pop_box = (1955, 588, 2975, 925)
    img = _draw_card(img, pop_box, radius=38, fill=(247, 245, 240, 252), outline=(44, 38, 32, 46), shadow_alpha=44, shadow_dy=24, shadow_blur=48)
    d = ImageDraw.Draw(img)
    f_pl = _font("seguisb.ttf", 35)
    f_pb = _font("segoeui.ttf", 34)

    d.text((2008, 634), "Hold off on outbound expansion.", font=f_pl, fill=(22, 25, 34, 255))
    d.text((2008, 692), "A 78% jump in CAC payback (9.2 → 16.4 mo)", font=f_pb, fill=(56, 62, 74, 255))
    d.text((2008, 742), "means new reps will burn cash for >1.3 yrs", font=f_pb, fill=(56, 62, 74, 255))
    d.text((2008, 792), "before breaking even — even with healthy", font=f_pb, fill=(56, 62, 74, 255))
    d.text((2008, 842), "112% NRR. Fix acquisition efficiency first.", font=f_pb, fill=(56, 62, 74, 255))

    # Typing caret at end of last line
    caret_x = 2008 + int(d.textlength("112% NRR. Fix acquisition efficiency first.", font=f_pb)) + 8
    d.rounded_rectangle((caret_x, 848, caret_x + 5, 886), radius=2, fill=(184, 89, 30, 220))

    # Cursor resting right on the highlighted line
    img = _draw_cursor(img, 1915, 496, scale=1.45)

    out = img.resize((W, H), Image.Resampling.LANCZOS)
    out.save(DOCS_ASSETS / "hero-banner.png", "PNG")
    print("Saved hero-banner.png")


def make_feature_bento() -> None:
    W, H = 1600, 740
    SS = 2
    w, h = W * SS, H * SS

    img = _warm_canvas(w, h, top=(251, 247, 240), bot=(244, 236, 224))
    img = _add_glow(img, (w * 0.25, h * 0.1, w * 0.75, h * 0.9), (235, 170, 114, 52), blur=160)

    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((32, 32, w - 32, h - 32), radius=56, outline=(176, 142, 106, 65), width=4)
    img = Image.alpha_composite(img, border)

    cards = [
        (
            (92, 92, 1570, 710),
            "01 · DUAL-VISION CONTEXT",
            "Full Screen + Exact Cursor Line",
            [
                "Captures your active monitor (768px overview) paired",
                "with a 1.3x close-up strip of the exact line under",
                "your pointer — never blind to page context.",
            ],
            "Zero raw text echoing",
        ),
        (
            (1630, 92, 3108, 710),
            "02 · GROQ LPU + FAILOVER",
            "Instant Blink-Fast Streaming",
            [
                "Streams over qwen/qwen3.8-27b on Groq LPUs for",
                "sub-second first-token feel, with automatic zero-",
                "downtime failover to gemini-3.1-flash-lite on 429s.",
            ],
            "Sub-second first token",
        ),
        (
            (92, 770, 1570, 1388),
            "03 · NATIVE WIN32 120FPS",
            "Soft Pearl macOS Micro-Popover",
            [
                "Per-pixel alpha UpdateLayeredWindow, 2x supersampled",
                "geometry, click-through (never steals focus), and",
                "invisible to screen recordings (WDA_EXCLUDEFROMCAPTURE).",
            ],
            "Zero dark-AI clutter",
        ),
        (
            (1630, 770, 3108, 1388),
            "04 · DIRECT SOLVER ENGINE",
            "Answers, Not Summaries",
            [
                "Hover a question or MCQ → direct solution. Hover a",
                "claim, metric, or code line → sharp analysis. Wraps",
                "up to 28 lines with zero mid-sentence cutoffs.",
            ],
            "Silent on blank space",
        ),
    ]

    f_tag = _font("seguisb.ttf", 28)
    f_title = _font("seguisb.ttf", 52)
    f_body = _font("segoeui.ttf", 35)
    f_chip = _font("seguisb.ttf", 27)

    for box, tag, title, lines, chip in cards:
        img = _draw_card(img, box, radius=44, fill=(255, 253, 249, 240), outline=(182, 152, 120, 72), shadow_alpha=24, shadow_dy=14, shadow_blur=28)
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = box
        # Subtle warm accent bar
        d.rounded_rectangle((x0 + 62, y0 + 62, x0 + 132, y0 + 72), radius=5, fill=(214, 114, 48, 255))
        d.text((x0 + 62, y0 + 96), tag, font=f_tag, fill=(176, 86, 30, 255))
        d.text((x0 + 62, y0 + 144), title, font=f_title, fill=(32, 24, 18, 255))

        ly = y0 + 236
        for ln in lines:
            d.text((x0 + 62, ly), ln, font=f_body, fill=(92, 78, 66, 255))
            ly += 54

        img, _ = _draw_pill(img, x0 + 62, y1 - 122, chip, f_chip, (248, 238, 224, 255), (146, 68, 22, 255), pad_x=28, pad_y=12)

    out = img.resize((W, H), Image.Resampling.LANCZOS)
    out.save(DOCS_ASSETS / "feature-bento.png", "PNG")
    print("Saved feature-bento.png")


def make_architecture_flow() -> None:
    W, H = 1600, 380
    SS = 2
    w, h = W * SS, H * SS

    img = _warm_canvas(w, h, top=(252, 248, 241), bot=(243, 235, 222))
    img = _add_glow(img, (w * 0.3, -h * 0.2, w * 0.7, h * 1.2), (235, 168, 108, 48), blur=120)

    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((32, 32, w - 32, h - 32), radius=52, outline=(176, 142, 106, 65), width=4)
    img = Image.alpha_composite(img, border)

    d = ImageDraw.Draw(img)
    d.text((100, 82), "END-TO-END LATENCY PIPELINE", font=_font("seguisb.ttf", 28), fill=(180, 88, 30, 255))
    d.text((100, 122), "From 200ms cursor dwell to 120fps Soft Pearl typewriter stream", font=_font("seguisb.ttf", 44), fill=(34, 26, 19, 255))

    steps = [
        ("1. Cursor Dwell", "~200ms rest", "UIA probe + cache"),
        ("2. Dual Vision", "Full + 1.3x line", "Active monitor strip"),
        ("3. Fast Stream", "Groq qwen3.8-27b", "Gemini 3.1 failover"),
        ("4. Soft Pearl UI", "Win32 120fps", "Click-through alpha"),
    ]

    card_w = 640
    gap = 128
    start_x = 100
    y0, y1 = 230, 640

    f_st = _font("seguisb.ttf", 40)
    f_hi = _font("seguisb.ttf", 32)
    f_sm = _font("segoeui.ttf", 30)

    for i, (t1, t2, t3) in enumerate(steps):
        x0 = start_x + i * (card_w + gap)
        x1 = x0 + card_w
        img = _draw_card(img, (x0, y0, x1, y1), radius=38, fill=(255, 253, 249, 244), outline=(182, 152, 120, 78), shadow_alpha=24, shadow_dy=12, shadow_blur=24)
        d = ImageDraw.Draw(img)
        d.text((x0 + 48, y0 + 56), t1, font=f_st, fill=(32, 24, 18, 255))
        d.text((x0 + 48, y0 + 132), t2, font=f_hi, fill=(184, 89, 30, 255))
        d.text((x0 + 48, y0 + 190), t3, font=f_sm, fill=(104, 90, 76, 255))
        # Subtle progress pill at bottom
        d.rounded_rectangle((x0 + 48, y1 - 76, x1 - 48, y1 - 62), radius=7, fill=(238, 224, 206, 255))
        d.rounded_rectangle((x0 + 48, y1 - 76, x0 + 48 + int((card_w - 96) * (0.28 + i * 0.24)), y1 - 62), radius=7, fill=(216, 114, 48, 255))

        if i < len(steps) - 1:
            ax0 = x1 + 26
            ax1 = x1 + gap - 26
            ay = (y0 + y1) // 2
            d.line((ax0, ay, ax1 - 14, ay), fill=(190, 124, 72, 220), width=7)
            d.polygon([(ax1, ay), (ax1 - 24, ay - 16), (ax1 - 24, ay + 16)], fill=(190, 124, 72, 220))

    out = img.resize((W, H), Image.Resampling.LANCZOS)
    out.save(DOCS_ASSETS / "architecture-flow.png", "PNG")
    print("Saved architecture-flow.png")


if __name__ == "__main__":
    DOCS_ASSETS.mkdir(parents=True, exist_ok=True)
    make_hero_banner()
    make_feature_bento()
    make_architecture_flow()
