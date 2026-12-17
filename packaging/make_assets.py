"""Generate Glint's warm/light tactile macOS icon and boutique Inno Setup 6.7 artwork.

All artwork is procedurally rendered at 2x-4x supersampling with Pillow — zero stock images,
zero dark-mode AI sparkles, pure warm alabaster, honey-amber glass, and roasted bronze-espresso ink.

Run: .venv\\Scripts\\python.exe packaging\\make_assets.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
FONT_DIR = Path(r"C:\Windows\Fonts")

# Warm Light Palette (Alabaster, Pearl, Champagne Sand, Burnished Amber, Espresso Ink)
CANVAS_BG = (250, 247, 241)        # #FAF7F1 — main wizard warm alabaster
SIDE_TOP = (245, 240, 230)         # #F5F0E6 — warm oat top
SIDE_BOT = (234, 225, 210)         # #EAE1D2 — warm champagne sand bottom

ESPRESSO = (38, 30, 23)            # #261E17 — primary warm dark ink (never pure black)
UMBER = (84, 72, 60)               # #54483C — warm body text
STONE = (134, 120, 105)            # #867869 — muted warm caption
RULE_WARM = (218, 208, 193)        # #DAD0C1 — subtle warm divider

HONEY_LIGHT = (253, 212, 114)      # #FDD472 — sunlit upper-left highlight
AMBER_CORE = (236, 126, 44)        # #EC7E2C — warm optical amber
TERRACOTTA = (196, 82, 24)         # #C45218 — burnished terracotta accent


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONT_DIR / name
    if p.is_file():
        return ImageFont.truetype(str(p), size)
    return ImageFont.truetype(str(FONT_DIR / "segoeui.ttf"), size)


def _superellipse_points(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    exp: float = 4.6,
    steps: int = 360,
) -> list[tuple[float, float]]:
    """True continuous-curvature Apple squircle polygon."""
    pts: list[tuple[float, float]] = []
    inv = 2.0 / exp
    for i in range(steps):
        theta = (2.0 * math.pi * i) / steps
        ct = math.cos(theta)
        st = math.sin(theta)
        x = cx + rx * (1.0 if ct >= 0 else -1.0) * (abs(ct) ** inv)
        y = cy + ry * (1.0 if st >= 0 else -1.0) * (abs(st) ** inv)
        pts.append((x, y))
    return pts


def _rounded_polygon(
    pts: list[tuple[float, float]],
    radius: float,
    arc_steps: int = 18,
) -> list[tuple[float, float]]:
    """Round every corner of a polygon with smooth circular fillets."""
    out: list[tuple[float, float]] = []
    m = len(pts)
    for i in range(m):
        p_prev = pts[(i - 1) % m]
        p_cur = pts[i]
        p_next = pts[(i + 1) % m]

        v1x, v1y = p_prev[0] - p_cur[0], p_prev[1] - p_cur[1]
        v2x, v2y = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = math.hypot(v1x, v1y) or 1.0
        l2 = math.hypot(v2x, v2y) or 1.0
        u1x, u1y = v1x / l1, v1y / l1
        u2x, u2y = v2x / l2, v2y / l2

        dot = max(-0.999, min(0.999, u1x * u2x + u1y * u2y))
        ang = math.acos(dot)
        tan_half = math.tan(ang / 2.0) or 1.0
        dist = min(radius / tan_half, l1 * 0.42, l2 * 0.42)
        eff_r = dist * tan_half

        t1 = (p_cur[0] + u1x * dist, p_cur[1] + u1y * dist)
        t2 = (p_cur[0] + u2x * dist, p_cur[1] + u2y * dist)

        bx, by = u1x + u2x, u1y + u2y
        bl = math.hypot(bx, by) or 1.0
        cd = dist / max(0.001, math.cos(ang / 2.0))
        cx = p_cur[0] + (bx / bl) * cd
        cy = p_cur[1] + (by / bl) * cd

        a1 = math.atan2(t1[1] - cy, t1[0] - cx)
        a2 = math.atan2(t2[1] - cy, t2[0] - cx)
        da = a2 - a1
        while da <= -math.pi:
            da += 2.0 * math.pi
        while da > math.pi:
            da -= 2.0 * math.pi

        for s in range(arc_steps + 1):
            a = a1 + da * (s / arc_steps)
            out.append((cx + math.cos(a) * eff_r, cy + math.sin(a) * eff_r))
    return out


def _diagonal_gradient(
    w: int,
    h: int,
    c_tl: tuple[int, int, int],
    c_mid: tuple[int, int, int],
    c_br: tuple[int, int, int],
) -> Image.Image:
    gw, gh = 96, 96
    small = Image.new("RGB", (gw, gh))
    px = small.load()
    denom = float((gw - 1) + (gh - 1))
    for y in range(gh):
        for x in range(gw):
            t = (x + y) / denom
            if t < 0.5:
                u = t * 2.0
                r = int(c_tl[0] + (c_mid[0] - c_tl[0]) * u)
                g = int(c_tl[1] + (c_mid[1] - c_tl[1]) * u)
                b = int(c_tl[2] + (c_mid[2] - c_tl[2]) * u)
            else:
                u = (t - 0.5) * 2.0
                r = int(c_mid[0] + (c_br[0] - c_mid[0]) * u)
                g = int(c_mid[1] + (c_br[1] - c_mid[1]) * u)
                b = int(c_mid[2] + (c_br[2] - c_mid[2]) * u)
            px[x, y] = (r, g, b)
    return small.resize((w, h), Image.Resampling.BICUBIC).convert("RGBA")


def _vertical_gradient(
    w: int,
    h: int,
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
) -> Image.Image:
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    denom = max(1, h - 1)
    for y in range(h):
        t = y / denom
        px[0, y] = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
    return strip.resize((w, h), Image.Resampling.NEAREST).convert("RGBA")


def render_glint_squircle(size: int = 1024, with_outer_shadow: bool = True) -> Image.Image:
    """Render Glint's Light/Warm macOS Squircle: Soft Pearl ceramic + Glowing Amber Popover + Sculpted Bronze Pointer."""
    ss = 2 if size >= 512 else 4
    n = size * ss
    canvas = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    cx, cy = n * 0.5, n * 0.5
    rad = n * (0.442 if with_outer_shadow else 0.480)
    squircle_pts = _superellipse_points(cx, cy, rad, exp=4.6, ry=rad)

    # 1) Soft warm drop shadow behind the squircle
    if with_outer_shadow:
        sh = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        sh_pts = _superellipse_points(cx, cy + n * 0.020, rad * 0.985, rad * 0.985, exp=4.6)
        ImageDraw.Draw(sh).polygon(sh_pts, fill=(96, 62, 32, 50))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=n * 0.026))
        canvas.alpha_composite(sh)

    # 2) Clean borderless macOS ceramic squircle (clipped strictly inside sq_mask)
    sq_mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(sq_mask).polygon(squircle_pts, fill=255)

    ceramic = _diagonal_gradient(
        n,
        n,
        (254, 252, 248),  # warm sunlit ivory top-left
        (248, 242, 233),  # soft pearl mid
        (237, 227, 212),  # champagne sand bottom-right
    )

    # Warm honey-peach sun glow behind the floating card
    bloom = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(bloom).ellipse((n * 0.22, n * 0.08, n * 0.92, n * 0.78), fill=(252, 192, 108, 92))
    bloom = bloom.filter(ImageFilter.GaussianBlur(radius=n * 0.095))
    ceramic.alpha_composite(bloom)

    tile_layer = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    tile_layer.paste(ceramic, (0, 0), sq_mask)

    # Whisper-thin warm champagne contour so it stands out cleanly on white taskbars without a heavy frame
    rim = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(rim).line(
        squircle_pts + [squircle_pts[0]],
        fill=(214, 200, 181, 210),
        width=max(2, int(n * 0.006)),
    )
    tile_layer.alpha_composite(rim)
    canvas.alpha_composite(tile_layer)

    # 3) Floating Luminous Honey-to-Terracotta Glass Popover Card (upper-right)
    cl, ct = int(n * 0.305), int(n * 0.210)
    cr, cb = int(n * 0.805), int(n * 0.590)
    crad = int(n * 0.094)

    card_sh = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(card_sh).rounded_rectangle(
        (cl, ct + int(n * 0.026), cr, cb + int(n * 0.028)),
        radius=crad,
        fill=(186, 84, 22, 86),
    )
    card_sh = card_sh.filter(ImageFilter.GaussianBlur(radius=n * 0.032))
    canvas.alpha_composite(card_sh)

    card_mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(card_mask).rounded_rectangle((cl, ct, cr, cb), radius=crad, fill=255)

    card_grad = _diagonal_gradient(n, n, HONEY_LIGHT, AMBER_CORE, TERRACOTTA)

    # Soft diagonal glass light-glint across the card
    glint_band = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(glint_band).polygon(
        [
            (cl - n * 0.04, ct + n * 0.16),
            (cl + n * 0.16, ct - n * 0.04),
            (cl + n * 0.33, ct - n * 0.04),
            (cl - n * 0.04, ct + n * 0.33),
        ],
        fill=(255, 250, 238, 88),
    )
    glint_band = glint_band.filter(ImageFilter.GaussianBlur(radius=n * 0.012))
    card_grad.alpha_composite(glint_band)

    # Two warm ivory insight pills inside the popover card
    pills = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pills)
    ph = max(4, int(n * 0.038))
    px1 = cl + int(n * 0.078)
    py1 = ct + int(n * 0.118)
    py2 = ct + int(n * 0.205)
    dp.rounded_rectangle((px1, py1, cr - int(n * 0.155), py1 + ph), radius=ph // 2, fill=(255, 252, 247, 248))
    dp.rounded_rectangle((px1, py2, cr - int(n * 0.080), py2 + int(ph * 0.86)), radius=ph // 2, fill=(255, 246, 234, 190))
    card_grad.alpha_composite(pills)

    card_comp = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    card_comp.paste(card_grad, (0, 0), card_mask)

    card_rim = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dcrim = ImageDraw.Draw(card_rim)
    inset = max(2, int(n * 0.005))
    dcrim.rounded_rectangle(
        (cl + inset, ct + inset, cr - inset, cb - inset),
        radius=max(4, crad - inset),
        outline=(255, 245, 225, 175),
        width=max(2, int(n * 0.007)),
    )
    card_comp.alpha_composite(card_rim)
    canvas.alpha_composite(card_comp)

    # 4) Sleek Modern Rounded-Delta Pointer (lower-left, pointing up-right to the card!)
    raw_delta = [
        (n * 0.445, n * 0.450),  # crisp upper-right tip touching the card's focal corner
        (n * 0.205, n * 0.560),  # left wing
        (n * 0.302, n * 0.625),  # concave tail notch
        (n * 0.362, n * 0.780),  # bottom wing
    ]
    smooth_ptr = _rounded_polygon(raw_delta, radius=n * 0.022, arc_steps=16)

    ptr_sh = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(ptr_sh).polygon(
        [(x + n * 0.008, y + n * 0.022) for x, y in smooth_ptr],
        fill=(72, 42, 20, 90),
    )
    ptr_sh = ptr_sh.filter(ImageFilter.GaussianBlur(radius=n * 0.020))
    canvas.alpha_composite(ptr_sh)

    ptr_layer = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dptr = ImageDraw.Draw(ptr_layer)
    halo_r = max(2.0, n * 0.0185)
    dptr.polygon(smooth_ptr, fill=(253, 250, 245, 255))
    dptr.line(smooth_ptr + [smooth_ptr[0]], fill=(253, 250, 245, 255), width=int(round(halo_r * 2)))
    for vx, vy in smooth_ptr:
        dptr.ellipse((vx - halo_r, vy - halo_r, vx + halo_r, vy + halo_r), fill=(253, 250, 245, 255))

    ptr_mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(ptr_mask).polygon(smooth_ptr, fill=255)

    bronze_grad = _diagonal_gradient(
        n,
        n,
        (108, 63, 36),  # warm roasted chestnut highlight
        (74, 42, 24),   # rich espresso-bronze core
        (50, 28, 17),   # deep warm umber tail
    )
    ptr_fill = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ptr_fill.paste(bronze_grad, (0, 0), ptr_mask)
    ptr_layer.alpha_composite(ptr_fill)
    canvas.alpha_composite(ptr_layer)

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def make_app_icon() -> None:
    mark = render_glint_squircle(1024, with_outer_shadow=True)
    mark.save(ASSETS / "glint-mark.png")

    mark_ico = render_glint_squircle(512, with_outer_shadow=False)
    sizes = [256, 128, 64, 48, 40, 32, 24, 20, 16]
    mark_ico.resize((256, 256), Image.Resampling.LANCZOS).save(
        ASSETS / "glint.ico",
        format="ICO",
        sizes=[(s, s) for s in sizes],
    )
    print("wrote", ASSETS / "glint-mark.png", "and", ASSETS / "glint.ico")


def make_wizard_small() -> None:
    """294x294 upper-right header emblem with transparent alpha so it floats seamlessly over the warm glow."""
    size = 294
    bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon = render_glint_squircle(size - 20, with_outer_shadow=True)
    bg.alpha_composite(icon, (10, 10))
    bg.save(ASSETS / "wizard-small.png")
    print("wrote", ASSETS / "wizard-small.png")


def make_wizard_backdrop() -> None:
    """1400x960 full-window warm alabaster & sunlit champagne ambient backdrop for Inno Setup 6.7."""
    w, h = 1400, 960
    img = _vertical_gradient(w, h, (251, 248, 243), (244, 238, 228))

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.ellipse((w - 520, -180, w + 160, 420), fill=(250, 204, 132, 60))
    dg.ellipse((-180, h - 380, 460, h + 180), fill=(238, 186, 124, 34))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=95))
    img.alpha_composite(glow)

    img.convert("RGB").save(ASSETS / "wizard-backdrop.png")
    print("wrote", ASSETS / "wizard-backdrop.png")


def make_wizard_side() -> None:
    """492x942 (164:314) warm editorial showcase panel for Welcome & Finish screens."""
    W, H, S = 492, 942, 2
    img = _vertical_gradient(W * S, H * S, SIDE_TOP, SIDE_BOT)

    def sc(v: float) -> int:
        return int(round(v * S))

    glow = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.ellipse((sc(220), sc(-90), sc(560), sc(250)), fill=(248, 186, 102, 82))
    dg.ellipse((sc(10), sc(310), sc(470), sc(640)), fill=(255, 252, 245, 115))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=sc(54)))
    img.alpha_composite(glow)

    arcs = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    da = ImageDraw.Draw(arcs)
    da.arc((sc(230), sc(-120), sc(670), sc(320)), start=110, end=245, fill=(214, 134, 58, 48), width=sc(1.5))
    da.arc((sc(270), sc(-80), sc(630), sc(280)), start=115, end=240, fill=(214, 134, 58, 30), width=sc(1.2))
    img.alpha_composite(arcs)

    icon = render_glint_squircle(sc(66), with_outer_shadow=True)
    img.alpha_composite(icon, (sc(40), sc(42)))

    d = ImageDraw.Draw(img)
    d.text((sc(118), sc(47)), "Glint", font=font("seguisb.ttf", sc(44)), fill=ESPRESSO)
    d.text((sc(44), sc(126)), "INSTANT CURSOR THINKING LENS", font=font("seguisb.ttf", sc(11.5)), fill=TERRACOTTA)

    d.text((sc(44), sc(154)), "Point at any line.", font=font("seguisb.ttf", sc(33)), fill=ESPRESSO)
    d.text((sc(44), sc(196)), "Understand in a blink.", font=font("seguisb.ttf", sc(33)), fill=UMBER)

    # Centerpiece Mockup: Document snippet + Soft Pearl live answer card
    doc_x, doc_y, doc_w, doc_h = 42, 286, 404, 86
    doc_layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ddoc = ImageDraw.Draw(doc_layer)
    ddoc.rounded_rectangle(
        (sc(doc_x), sc(doc_y), sc(doc_x + doc_w), sc(doc_y + doc_h)),
        radius=sc(13),
        fill=(248, 244, 237, 215),
        outline=(221, 211, 196, 255),
        width=sc(1.2),
    )
    ddoc.rounded_rectangle(
        (sc(doc_x + 12), sc(doc_y + 40), sc(doc_x + doc_w - 12), sc(doc_y + 68)),
        radius=sc(7),
        fill=(248, 193, 108, 62),
    )
    ddoc.text((sc(doc_x + 18), sc(doc_y + 14)), "Q4 PIPELINE REVIEW  ·  ROW 14", font=font("seguisb.ttf", sc(10)), fill=STONE)
    ddoc.text((sc(doc_x + 18), sc(doc_y + 44)), "Conversion 62%  (103 delivered / 236 total)", font=font("seguisb.ttf", sc(13.5)), fill=ESPRESSO)
    img.alpha_composite(doc_layer)

    px, py, pw, ph = 56, 384, 394, 178
    sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        (sc(px), sc(py + 8), sc(px + pw), sc(py + ph + 10)),
        radius=sc(16),
        fill=(62, 45, 26, 52),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=sc(14)))
    img.alpha_composite(sh)

    pop = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    dpop = ImageDraw.Draw(pop)
    dpop.rounded_rectangle(
        (sc(px), sc(py), sc(px + pw), sc(py + ph)),
        radius=sc(16),
        fill=(252, 250, 246, 252),
        outline=(212, 201, 186, 255),
        width=sc(1.3),
    )
    dpop.rounded_rectangle(
        (sc(px + 1.5), sc(py + 1.5), sc(px + pw - 1.5), sc(py + ph - 1.5)),
        radius=sc(15),
        outline=(255, 255, 255, 230),
        width=sc(1.2),
    )

    f_lead = font("seguisb.ttf", sc(14))
    f_body = font("segoeui.ttf", sc(14))
    tx0 = sc(px + 18)
    ty0 = sc(py + 18)
    lh = sc(23)

    lead_txt = "Funnel mismatch (43.6% raw)"
    body_l1 = " — 103 of 236"
    dpop.text((tx0, ty0), lead_txt, font=f_lead, fill=ESPRESSO)
    lw = int(dpop.textlength(lead_txt, font=f_lead))
    dpop.text((tx0 + lw, ty0), body_l1, font=f_body, fill=UMBER)

    sample_lines = [
        "equals 43.6%, so 62% measures Live-to-Pilot",
        "stage conversion rather than total intake.",
        "Rebalancing the 88 open backlog items is",
        "the fastest lever to lift throughput.",
    ]
    for idx, sl in enumerate(sample_lines, start=1):
        ly_i = ty0 + idx * lh
        dpop.text((tx0, ly_i), sl, font=f_body, fill=UMBER)
        if idx == len(sample_lines):
            cw_end = tx0 + int(dpop.textlength(sl, font=f_body)) + sc(4)
            dpop.rounded_rectangle(
                (cw_end, ly_i + sc(3), cw_end + sc(2.2), ly_i + sc(17)),
                radius=sc(1),
                fill=TERRACOTTA + (220,),
            )

    cx_p, cy_p = sc(52), sc(352)
    cs = sc(28)
    cpoly = [
        (cx_p, cy_p),
        (cx_p, cy_p + int(cs * 0.88)),
        (cx_p + int(cs * 0.25), cy_p + int(cs * 0.68)),
        (cx_p + int(cs * 0.42), cy_p + int(cs * 1.03)),
        (cx_p + int(cs * 0.58), cy_p + int(cs * 0.95)),
        (cx_p + int(cs * 0.41), cy_p + int(cs * 0.60)),
        (cx_p + int(cs * 0.68), cy_p + int(cs * 0.60)),
    ]
    dpop.line(cpoly + [cpoly[0]], fill=(253, 251, 247, 255), width=sc(3.2))
    dpop.polygon(cpoly, fill=(76, 44, 25, 255))
    img.alpha_composite(pop)

    d = ImageDraw.Draw(img)
    d.line((sc(44), sc(612), sc(448), sc(612)), fill=RULE_WARM, width=sc(1.2))

    features = [
        ("Direct solver & critic", "Answers questions and unpacks metrics"),
        ("Full-screen + line vision", "Sees the whole page and exact cursor line"),
        ("Soft Pearl click-through", "Zero focus theft, zero mid-sentence cutoffs"),
    ]
    fy = 640
    for title_f, sub_f in features:
        d.ellipse((sc(46), sc(fy + 7), sc(55), sc(fy + 16)), fill=AMBER_CORE)
        d.text((sc(68), sc(fy)), title_f, font=font("seguisb.ttf", sc(15)), fill=ESPRESSO)
        d.text((sc(68), sc(fy + 22)), sub_f, font=font("segoeui.ttf", sc(13)), fill=STONE)
        fy += 64

    d.line((sc(44), sc(862), sc(448), sc(862)), fill=RULE_WARM, width=sc(1.2))
    d.text((sc(44), sc(884)), "Glint 0.1.0", font=font("seguisb.ttf", sc(12.5)), fill=UMBER)
    right = "Windows 10 & 11  ·  64-bit"
    rb = d.textbbox((0, 0), right, font=font("segoeui.ttf", sc(12.5)))
    d.text((sc(448) - (rb[2] - rb[0]), sc(884)), right, font=font("segoeui.ttf", sc(12.5)), fill=STONE)
    d.line((W * S - sc(1), 0, W * S - sc(1), H * S), fill=(221, 211, 196), width=sc(2))

    out = img.resize((W, H), Image.Resampling.LANCZOS).convert("RGB")
    out.save(ASSETS / "wizard-side.png")
    print("wrote", ASSETS / "wizard-side.png")


def _draw_keycap(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, s: int) -> int:
    f = font("seguisb.ttf", 12 * s)
    tw = int(draw.textlength(label, font=f))
    pad_x = 10 * s
    kw = tw + pad_x * 2
    kh = 26 * s
    draw.rounded_rectangle((x, y + 2 * s, x + kw, y + kh + 2 * s), radius=7 * s, fill=(210, 198, 181, 255))
    draw.rounded_rectangle((x, y, x + kw, y + kh), radius=7 * s, fill=(253, 251, 247, 255), outline=(204, 191, 173, 255), width=max(1, s))
    draw.text((x + pad_x, y + 4 * s), label, font=f, fill=ESPRESSO + (255,))
    return kw


def make_shortcuts_card() -> None:
    """Render a crisp 2x Soft Pearl shortcut cheat-sheet card at exact 5.84:1 wizard surface ratio."""
    W, H, S = 584, 100, 2
    canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    d.rounded_rectangle(
        (2 * S, 2 * S, (W - 3) * S, (H - 3) * S),
        radius=12 * S,
        fill=(253, 251, 247, 246),
        outline=(219, 208, 192, 255),
        width=max(2, int(1.2 * S)),
    )

    f_title = font("seguisb.ttf", int(12.5 * S))
    f_desc = font("segoeui.ttf", int(11.5 * S))
    f_plus = font("seguisb.ttf", int(11.5 * S))

    rx, ry = 16 * S, 12 * S
    w1 = _draw_keycap(d, rx, ry, "Alt", S)
    d.text((rx + w1 + 6 * S, ry + 4 * S), "+", font=f_plus, fill=STONE + (255,))
    w2 = _draw_keycap(d, rx + w1 + 18 * S, ry, "G", S)

    tx = rx + w1 + w2 + 32 * S
    d.text((tx, ry - 2 * S), "Toggle Glint On / Off", font=f_title, fill=ESPRESSO + (255,))
    d.text((tx, ry + 15 * S), "Also works with Ctrl + Shift + Space anywhere on screen", font=f_desc, fill=STONE + (255,))

    d.line((16 * S, 50 * S, (W - 16) * S, 50 * S), fill=(234, 226, 214, 255), width=S)

    ry2 = 60 * S
    w3 = _draw_keycap(d, rx, ry2, "Alt", S)
    d.text((rx + w3 + 6 * S, ry2 + 4 * S), "+", font=f_plus, fill=STONE + (255,))
    _draw_keycap(d, rx + w3 + 18 * S, ry2, "S", S)

    d.text((tx, ry2 - 2 * S), "Pin / Freeze Answer Card", font=f_title, fill=ESPRESSO + (255,))
    d.text((tx, ry2 + 15 * S), "Locks the card in place while you move your mouse to type", font=f_desc, fill=STONE + (255,))

    out = canvas.resize((W, H), Image.Resampling.LANCZOS)
    out.save(ASSETS / "shortcuts-card.png")
    print("wrote", ASSETS / "shortcuts-card.png")


def make_icon_contact_sheet() -> None:
    """Render a multi-size preview strip (256, 64, 32, 16) on light & dark taskbars to verify legibility."""
    sheet = Image.new("RGBA", (620, 300), (247, 243, 235, 255))
    d = ImageDraw.Draw(sheet)
    d.rounded_rectangle((310, 165, 595, 275), radius=14, fill=(28, 28, 30, 255))
    d.rounded_rectangle((310, 30, 595, 145), radius=14, fill=(255, 255, 255, 255), outline=(225, 218, 206, 255))

    big = render_glint_squircle(240, with_outer_shadow=True)
    sheet.alpha_composite(big, (28, 30))

    x = 334
    for s in (64, 48, 32, 24, 16):
        ic = render_glint_squircle(s, with_outer_shadow=(s >= 48))
        sheet.alpha_composite(ic, (x, 88 - s // 2))
        sheet.alpha_composite(ic, (x, 220 - s // 2))
        x += s + 18

    sheet.convert("RGB").save(ASSETS / "icon-preview-sheet.png")
    print("wrote", ASSETS / "icon-preview-sheet.png")


if __name__ == "__main__":
    make_app_icon()
    make_wizard_small()
    make_wizard_backdrop()
    make_wizard_side()
    make_shortcuts_card()
    make_icon_contact_sheet()
