"""Funky Park - home-made animated rides and decor for U.B. Funkeys, drawn with cairo.

Every asset returns (movie, meta): meta = anchor (the point standing on the zone node, in movie
pixels), footprint (cells blocked around the node), size.
"""
import math, random
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageFilter, ImageDraw, ImageFont
from swfkit import Movie, mat

OUT = (0x2B / 255, 0x23 / 255, 0x40 / 255)
def hexc(h, a=1.0):
    return ((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255, a)
def shade(h, f):
    r, g, b = h >> 16 & 255, h >> 8 & 255, h & 255
    if f >= 0: r, g, b = r + (255 - r) * f, g + (255 - g) * f, b + (255 - b) * f
    else: r, g, b = r * (1 + f), g * (1 + f), b * (1 + f)
    return (int(r) << 16) | (int(g) << 8) | int(b)

RED, YEL, BLU, PUR, PNK, GRN, ORA, TEA, CRE = 0xE8413C, 0xFFC93C, 0x3FA7F5, 0x8E5CF7, 0xFF6FB1, 0x4CD96B, 0xFF8A2B, 0x29C7B8, 0xFFF4D6
METAL = 0x9AA6B8
PAL = [RED, YEL, BLU, PUR, PNK, GRN, ORA, TEA]

# ------------------------------------------------------------------ cairo helpers
def canvas(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    return s, c
def pil(s):
    s.flush()
    a = np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, buffer=s.get_data()).copy()
    al = a[:, :, 3:4].astype(np.float32)
    rgb = np.where(al > 0, a[:, :, :3].astype(np.float32) * 255 / np.maximum(al, 1), 0)
    out = np.concatenate([rgb[:, :, 2:3], rgb[:, :, 1:2], rgb[:, :, 0:1], al], axis=2)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
def ell(c, cx, cy, rx, ry):
    c.save(); c.translate(cx, cy); c.scale(max(rx, 0.01), max(ry, 0.01)); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); c.close_path()
def poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()
def lin(c, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, col in stops: g.add_color_stop_rgba(o, *(hexc(col) if isinstance(col, int) else col))
    return g
def rad(c, cx, cy, r0, r1, stops, fx=None, fy=None):
    g = cairo.RadialGradient(fx if fx is not None else cx, fy if fy is not None else cy, r0, cx, cy, r1)
    for o, col in stops: g.add_color_stop_rgba(o, *(hexc(col) if isinstance(col, int) else col))
    return g
def paint(c, src, outline=3.0, keep=False):
    c.set_source(src) if not isinstance(src, int) else c.set_source_rgba(*hexc(src))
    c.fill_preserve()
    if outline:
        c.set_source_rgb(*OUT); c.set_line_width(outline); c.stroke_preserve()
    if not keep: c.new_path()
def line(c, pts, width, col, outline=2.0):
    if outline:
        c.set_source_rgb(*OUT); c.set_line_width(width + 2 * outline)
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
    c.set_source_rgba(*hexc(col)); c.set_line_width(width)
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
def glow(img, radius=6, boost=1.6):
    """soft halo around the bright parts of an RGBA image (light bulbs)"""
    g = img.filter(ImageFilter.GaussianBlur(radius))
    a = g.getchannel('A').point(lambda v: min(255, int(v * boost)))
    g.putalpha(a)
    out = Image.new('RGBA', img.size); out.alpha_composite(g); out.alpha_composite(img)
    return out
def bulbs(w, h, pts, col=0xFFF2A8, r=4.0, halo=7):
    s, c = canvas(w, h)
    for (x, y) in pts:
        ell(c, x, y, r, r); c.set_source(rad(c, x - r * 0.3, y - r * 0.3, 0, r, [(0, 0xFFFFFF), (0.5, col), (1, shade(col, -0.15))])); c.fill()
    return glow(pil(s), halo, 2.2)
def text_img(txt, size, col=(255, 255, 255), stroke=(43, 35, 64), sw=4, font='DejaVuSans-Bold.ttf'):
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + font, size)
    d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=sw)
    im = Image.new('RGBA', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4))
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), txt, font=f, fill=col, stroke_width=sw, stroke_fill=stroke)
    return im

def ground_shadow(c, cx, cy, rx, ry, a=0.28):
    c.new_path()
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.7, 0, 0, 0, a * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.save(); c.translate(cx, cy); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.set_source(g); c.fill(); c.restore()

def platform(c, cx, cy, rx, ry, depth, top, side, rim=None):
    """round iso platform (cylinder slice)"""
    c.move_to(cx - rx, cy); c.line_to(cx - rx, cy + depth)
    c.save(); c.translate(cx, cy + depth); c.scale(rx, ry); c.arc_negative(0, 0, 1, math.pi, 0); c.restore()
    c.line_to(cx + rx, cy); c.close_path()
    paint(c, lin(c, cx - rx, 0, cx + rx, 0, [(0, shade(side, -0.25)), (0.45, side), (1, shade(side, -0.35))]))
    ell(c, cx, cy, rx, ry)
    paint(c, rad(c, cx - rx * 0.2, cy - ry * 0.3, 0, rx * 1.1, [(0, shade(top, 0.25)), (1, shade(top, -0.1))]))
    if rim:
        ell(c, cx, cy, rx * 0.86, ry * 0.86); c.set_source_rgba(*hexc(rim, 0.9)); c.set_line_width(4); c.stroke()

# ================================================================== FERRIS WHEEL
def ferris():
    W, H = 520, 640; hub = (260, 250); R = 205
    m = Movie(W, H)
    # back: platform, shadow, back legs
    s, c = canvas(W, H)
    ground_shadow(c, 260, 600, 230, 70)
    platform(c, 260, 588, 170, 46, 22, 0xD9C7A3, RED, rim=YEL)
    for dx in (-130, 130):
        line(c, [(hub[0] - 6, hub[1]), (hub[0] + dx * 0.8 - 10, 580)], 14, shade(METAL, -0.25))
    back = m.bitmap(pil(s), (0, 0))
    # wheel
    s, c = canvas(2 * R + 40, 2 * R + 40); o = R + 20
    for k in range(16):
        a = 2 * math.pi * k / 16
        line(c, [(o, o), (o + R * math.cos(a), o + R * math.sin(a))], 4, 0xE9EEF5, 1.2)
    for rr, wdt, col in ((R, 10, 0xF4F6FA), (R - 16, 5, YEL), (62, 8, 0xF4F6FA)):
        ell(c, o, o, rr, rr); c.set_source_rgb(*OUT); c.set_line_width(wdt + 4); c.stroke()
        ell(c, o, o, rr, rr); c.set_source_rgba(*hexc(col)); c.set_line_width(wdt); c.stroke()
    for k in range(16):  # cross braces
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        line(c, [(o + R * math.cos(a0), o + R * math.sin(a0)), (o + (R - 16) * math.cos(a1), o + (R - 16) * math.sin(a1))], 2.5, 0xDDE3EC, 1)
    ell(c, o, o, 30, 30); paint(c, rad(c, o - 8, o - 8, 0, 34, [(0, 0xFFFFFF), (1, RED)]))
    ell(c, o, o, 12, 12); paint(c, YEL, 2)
    wheel = m.bitmap(pil(s), (o, o))
    lights_a = m.bitmap(bulbs(2 * R + 40, 2 * R + 40, [(o + (R + 1) * math.cos(2 * math.pi * k / 32), o + (R + 1) * math.sin(2 * math.pi * k / 32)) for k in range(0, 32, 2)], 0xFFE45C, 6), (o, o))
    lights_b = m.bitmap(bulbs(2 * R + 40, 2 * R + 40, [(o + (R + 1) * math.cos(2 * math.pi * k / 32), o + (R + 1) * math.sin(2 * math.pi * k / 32)) for k in range(1, 32, 2)], 0xFF6FD8, 6), (o, o))
    # gondolas (pivot = hanging point)
    gond = []
    for col in (RED, BLU, YEL, PUR, GRN, PNK):
        s, c = canvas(70, 80)
        line(c, [(35, 4), (35, 18)], 3, METAL, 1.2)
        c.move_to(10, 22); c.curve_to(14, 12, 56, 12, 60, 22); c.close_path(); paint(c, lin(c, 0, 12, 0, 24, [(0, shade(col, 0.35)), (1, col)]), 2.5)
        rrect(c, 12, 22, 46, 36, 9); paint(c, lin(c, 12, 0, 58, 0, [(0, shade(col, 0.15)), (0.5, col), (1, shade(col, -0.3))]), 2.5)
        rrect(c, 18, 28, 34, 14, 5); paint(c, lin(c, 0, 28, 0, 42, [(0, 0xCFF2FF), (1, 0x7CC8F0)]), 1.8)
        ell(c, 35, 60, 24, 6); paint(c, shade(col, -0.35), 2)
        gond.append(m.bitmap(pil(s), (35, 4)))
    # front legs + hub cap
    s, c = canvas(W, H)
    for dx in (-130, 130):
        line(c, [(hub[0] + 6, hub[1]), (hub[0] + dx, 590)], 16, METAL)
        line(c, [(hub[0] + dx * 0.45, 420), (hub[0] + dx * 0.62, 470)], 6, shade(METAL, -0.1), 1.5)
    line(c, [(hub[0] - 75, 440), (hub[0] + 75, 440)], 7, shade(METAL, -0.15), 1.5)
    ell(c, hub[0], hub[1], 18, 18); paint(c, rad(c, hub[0] - 5, hub[1] - 5, 0, 20, [(0, 0xFFFFFF), (1, METAL)]))
    # little booth sign
    rrect(c, 205, 545, 110, 34, 8); paint(c, lin(c, 0, 545, 0, 579, [(0, PUR), (1, shade(PUR, -0.3))]))
    front = m.bitmap(pil(s), (0, 0))
    sign = m.bitmap(text_img('GRANDE ROUE', 15, sw=3), (0, 0))
    F = 120   # 30 deg in 120 frames -> perfect loop (12-fold symmetric wheel, 6 colours x2)
    for f in range(F):
        rot = 30.0 * f / F
        items = [(1, back, mat(), 1.0), (2, wheel, mat(rot=rot, tx=hub[0], ty=hub[1]), 1.0)]
        blink = (f // 8) % 2
        items.append((3, lights_a, mat(rot=rot, tx=hub[0], ty=hub[1]), 1.0 if blink else 0.35))
        items.append((4, lights_b, mat(rot=rot, tx=hub[0], ty=hub[1]), 0.35 if blink else 1.0))
        for k in range(12):
            a = math.radians(rot + 30 * k)
            gx, gy = hub[0] + R * math.cos(a), hub[1] + R * math.sin(a)
            sw = 3.5 * math.sin(2 * math.pi * (f / F * 2 + k / 6))
            items.append((10 + k, gond[k % 6], mat(rot=sw, tx=gx, ty=gy), 1.0))
        items.append((40, front, mat(), 1.0))
        items.append((41, sign, mat(tx=260 - sign.img.size[0] / 2, ty=552), 1.0))
        m.frame(items)
    return m, {'anchor': (260, 588), 'busy': disc(4)}

def disc(r):
    """cells within r (diamond-ish) around the node"""
    return [(a, b) for a in range(-r, r + 1) for b in range(-r, r + 1) if abs(a) + abs(b) <= r + 1]

# ================================================================== CAROUSEL
def horse(col, mane):
    s, c = canvas(110, 90)
    # legs
    for (x0, x1) in ((36, 30), (46, 52), (70, 64), (80, 88)):
        line(c, [(x0, 50), (x1, 76)], 6, shade(col, -0.1), 1.6)
    # body
    c.move_to(28, 46); c.curve_to(26, 30, 84, 28, 88, 44); c.curve_to(90, 58, 30, 62, 28, 46); c.close_path()
    paint(c, lin(c, 0, 28, 0, 62, [(0, shade(col, 0.4)), (0.6, col), (1, shade(col, -0.25))]), 2.5)
    # neck + head
    c.move_to(76, 42); c.curve_to(80, 22, 88, 12, 98, 14); c.curve_to(108, 18, 106, 30, 96, 32); c.curve_to(92, 34, 90, 40, 88, 48); c.close_path()
    paint(c, lin(c, 0, 12, 0, 48, [(0, shade(col, 0.4)), (1, col)]), 2.5)
    ell(c, 97, 20, 2.2, 2.2); c.set_source_rgb(*OUT); c.fill()
    # mane + tail
    c.move_to(80, 22); c.curve_to(70, 26, 72, 38, 78, 44); c.curve_to(76, 34, 82, 28, 86, 20); c.close_path(); paint(c, mane, 2)
    c.move_to(30, 40); c.curve_to(14, 38, 10, 54, 16, 64); c.curve_to(20, 54, 24, 48, 32, 46); c.close_path(); paint(c, mane, 2)
    # saddle
    c.move_to(46, 34); c.curve_to(52, 28, 66, 28, 70, 34); c.line_to(66, 46); c.line_to(50, 46); c.close_path(); paint(c, RED, 2)
    return pil(s)

def carousel():
    W, H = 440, 430; cx, ty, by = 220, 150, 352     # roof rim y, floor y
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, cx, 392, 215, 55)
    platform(c, cx, by, 180, 48, 26, 0xF3E2C0, PUR, rim=YEL)
    back = m.bitmap(pil(s), (0, 0))
    s, c = canvas(W, H)   # centre column
    rrect(c, cx - 26, ty - 10, 52, by - ty + 10, 10)
    paint(c, lin(c, cx - 26, 0, cx + 26, 0, [(0, shade(YEL, -0.3)), (0.4, shade(YEL, 0.5)), (1, shade(YEL, -0.35))]))
    for y in range(ty + 30, by - 20, 40):
        rrect(c, cx - 22, y, 44, 16, 6); paint(c, lin(c, cx - 22, 0, cx + 22, 0, [(0, shade(BLU, -0.2)), (0.5, shade(BLU, 0.4)), (1, shade(BLU, -0.3))]), 2)
    column = m.bitmap(pil(s), (0, 0))
    hs = []
    for col, mane in ((0xFFFFFF, YEL), (0xF6C9A8, shade(ORA, -0.2)), (0xC9E7FF, PUR), (0xFFD4EC, BLU)):
        img = horse(col, mane)
        hs.append((m.bitmap(img, (55, 60)), m.bitmap(img.transpose(Image.FLIP_LEFT_RIGHT), (55, 60))))
    pl = Image.new('RGBA', (8, 240)); d = ImageDraw.Draw(pl)
    d.rectangle([0, 0, 7, 239], fill=(43, 35, 64)); d.rectangle([2, 0, 5, 239], fill=(255, 215, 90))
    pole = m.bitmap(pl, (4, 239))
    # roof frames: 16 stripes, pattern period 2 stripes = 45 deg -> 12 frames per period
    roofs = []
    for i in range(12):
        s, c = canvas(W, 200); off = math.radians(45.0 * i / 12)
        apex = (cx, 18); rx, ry, rim = 200, 52, 120
        segs = []
        for k in range(16):
            a0 = off + 2 * math.pi * k / 16; a1 = a0 + 2 * math.pi / 16
            segs.append((math.sin((a0 + a1) / 2), a0, a1, k))
        for sn, a0, a1, k in sorted(segs):
            n = 6; pts = [apex] + [(cx + rx * math.cos(a0 + (a1 - a0) * j / n), rim + ry * math.sin(a0 + (a1 - a0) * j / n)) for j in range(n + 1)]
            col = RED if k % 2 == 0 else CRE
            lum = 0.15 * sn
            poly(c, pts); c.set_source_rgba(*hexc(shade(col, lum))); c.fill_preserve(); c.set_source_rgba(*OUT, 0.35); c.set_line_width(1); c.stroke()
        # scalloped valance (front half)
        for k in range(28):
            a = off + 2 * math.pi * k / 28
            if math.sin(a) < -0.15: continue
            x, y = cx + rx * math.cos(a), rim + ry * math.sin(a)
            ell(c, x, y + 6, 11, 9); paint(c, YEL if k % 2 else BLU, 2)
        ell(c, cx, 18, 14, 9); paint(c, YEL, 2)
        roofs.append(m.bitmap(pil(s), (0, 0)))
    flag = []
    for i in range(6):
        s, c = canvas(80, 60); ph = 2 * math.pi * i / 6
        line(c, [(12, 50), (12, 4)], 3, METAL, 1.2)
        pts = [(13, 6)] + [(13 + x, 6 + 5 * math.sin(ph + x / 10) + x * 0.05) for x in range(0, 50, 5)] + \
              [(13 + x, 26 + 5 * math.sin(ph + x / 10) - x * 0.15) for x in range(45, -1, -5)]
        poly(c, pts); paint(c, lin(c, 13, 0, 63, 0, [(0, PNK), (1, PUR)]), 2)
        flag.append(m.bitmap(pil(s), (12, 50)))
    lb = [(cx + 178 * math.cos(2 * math.pi * k / 24), by + 13 + 47 * math.sin(2 * math.pi * k / 24)) for k in range(24) if math.sin(2 * math.pi * k / 24) > 0.05]
    la = m.bitmap(bulbs(W, H, lb[::2], 0xFFE45C, 4.5), (0, 0)); lbb = m.bitmap(bulbs(W, H, lb[1::2], 0x7FE7FF, 4.5), (0, 0))
    F = 180    # 90 deg -> horses (4 designs x2) back to the same picture
    for f in range(F):
        rot = 90.0 * f / F
        items = [(1, back, mat(), 1.0)]
        blink = (f // 10) % 2
        items += [(2, la, mat(), 1.0 if blink else 0.3), (3, lbb, mat(), 0.3 if blink else 1.0)]
        hp = []
        for k in range(8):
            a = math.radians(rot + 45 * k)
            x, y = cx + 128 * math.cos(a), by - 6 + 34 * math.sin(a)
            bob = 10 * math.sin(2 * math.pi * (2 * f / F) + k * 1.7)
            sc = 0.86 + 0.14 * (math.sin(a) + 1) / 2
            pic = hs[k % 4][0 if math.sin(a) >= 0 else 1]      # moving left in front, right at the back
            hp.append((y, pole, mat(sx=1, sy=(y - ty + 6) / 239.0, tx=x, ty=y), None))
            hp.append((y + 0.01, pic, mat(sx=sc, sy=sc, tx=x, ty=y - 70 + bob), None))
        hp.sort(key=lambda t: t[0])
        back_h = [h for h in hp if h[0] < by - 6]; front_h = [h for h in hp if h[0] >= by - 6]
        d = 10
        for y, pic, mm, _ in back_h: items.append((d, pic, mm, 1.0)); d += 1
        items.append((40, column, mat(), 1.0))
        d = 41
        for y, pic, mm, _ in front_h: items.append((d, pic, mm, 1.0)); d += 1
        items.append((70, roofs[int(f % (F / 4) * 12 / (F / 4)) % 12], mat(ty=ty - 120), 1.0))
        items.append((71, flag[(f // 4) % 6], mat(tx=cx, ty=ty - 104), 1.0))
        m.frame(items)
    return m, {'anchor': (cx, by + 10), 'busy': disc(4)}

# ================================================================== ROLLER COASTER
def coaster():
    W, H = 780, 560; cx, cy = 390, 420; RX, RY = 320, 105
    def hgt(t):  # height profile along the loop (t in 0..1)
        return 40 + 200 * max(0, math.sin(math.pi * min(1, t / 0.32))) ** 1.2 * (1 if t < 0.32 else 0) \
            + 120 * max(0, math.sin(2 * math.pi * (t - 0.32) / 0.34)) * (1 if 0.32 <= t < 0.66 else 0) \
            + 80 * max(0, math.sin(2 * math.pi * (t - 0.66) / 0.34)) * (1 if t >= 0.66 else 0)
    N = 600
    P = []
    for i in range(N):
        t = i / N; a = 2 * math.pi * t
        P.append((cx + RX * math.cos(a), cy + RY * math.sin(a) - hgt(t), cy + RY * math.sin(a), math.sin(a), t))
    m = Movie(W, H)
    def track(sel):
        s, c = canvas(W, H)
        if sel == 'back':
            ground_shadow(c, cx, cy + 20, RX + 40, RY + 30, 0.22)
            for i in range(0, N, 15):   # supports
                x, y, gy, sn, t = P[i]
                if gy - y > 20: line(c, [(x, y + 6), (x, gy)], 5, shade(METAL, -0.15 + 0.15 * sn), 1.4)
        segs = [i for i in range(N) if (P[i][3] < 0) == (sel == 'back')]
        for w, col in ((15, OUT), (11, RED), (3, shade(RED, 0.5))):
            c.set_line_width(w); c.set_source_rgba(*(hexc(col) if isinstance(col, int) else (*col, 1)))
            run = []
            for i in range(N + 1):
                j = i % N
                if j in segs: run.append(P[j][:2])
                elif run:
                    c.move_to(*run[0]); [c.line_to(*p) for p in run[1:]]; c.stroke(); run = []
            if run: c.move_to(*run[0]); [c.line_to(*p) for p in run[1:]]; c.stroke()
        if sel == 'front':
            for i in range(0, N, 15):
                x, y, gy, sn, t = P[i]
                if sn >= 0 and gy - y > 20: line(c, [(x, y + 6), (x, gy)], 5, shade(METAL, 0.1), 1.4)
            # station
            rrect(c, cx - 70, cy + RY - 40, 140, 44, 8); paint(c, lin(c, 0, cy + RY - 40, 0, cy + RY + 4, [(0, YEL), (1, ORA)]))
        return pil(s)
    tb = m.bitmap(track('back'), (0, 0)); tf = m.bitmap(track('front'), (0, 0))
    sign = m.bitmap(text_img('SUPER COASTER', 16, sw=3), (0, 0))
    cars = []
    for col in (BLU, GRN, PUR):
        s, c = canvas(64, 50)
        c.move_to(4, 22); c.line_to(60, 22); c.line_to(56, 42); c.line_to(8, 42); c.close_path()
        paint(c, lin(c, 0, 22, 0, 42, [(0, shade(col, 0.35)), (1, shade(col, -0.2))]), 2.5)
        for hx, hc in ((20, 0xFFD2A6), (42, 0xC9F2C0)):
            ell(c, hx, 14, 8, 8); paint(c, hc, 2)
            line(c, [(hx - 6, 12), (hx - 12, 0)], 3, hc, 1.2); line(c, [(hx + 6, 12), (hx + 12, 0)], 3, hc, 1.2)
        for wx in (14, 50): ell(c, wx, 43, 5, 5); paint(c, 0x444444, 1.5)
        cars.append(m.bitmap(pil(s), (32, 44)))
    # speed from energy: v = sqrt(v0^2 + 2g(hmax-h))
    hs = [hgt(i / N) for i in range(N)]; hm = max(hs)
    v = [math.sqrt(4 + 0.25 * (hm - h)) for h in hs]
    cum = [0]
    for i in range(N): cum.append(cum[-1] + 1 / v[i])
    F = 240
    def idx_at(f):
        target = cum[-1] * f / F
        lo = 0
        while cum[lo + 1] < target: lo += 1
        return lo
    for f in range(F):
        items = [(1, tb, mat(), 1.0), (30, tf, mat(), 1.0), (60, sign, mat(tx=cx - sign.img.size[0] / 2, ty=cy + RY - 30), 1.0)]
        i0 = idx_at(f)
        for k in range(3):
            i = (i0 - k * 16) % N
            x, y, gy, sn, t = P[i]; x2, y2 = P[(i + 3) % N][:2]
            ang = math.degrees(math.atan2(y2 - y, x2 - x))
            flip = x2 < x
            mm = mat(rot=ang + (180 if flip else 0), sx=-1 if flip else 1, tx=x, ty=y - 4)
            items.append(((20 if sn < 0 else 40) + k, cars[k], mm, 1.0))
        m.frame(items)
    return m, {'anchor': (cx, cy + RY), 'busy': [(a, b) for a in range(-7, 8) for b in range(-7, 8) if abs(a - b) <= 9 and abs(a + b) <= 4]}

# ================================================================== DROP TOWER
def droptower():
    W, H = 240, 700; cx, base = 120, 640
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, cx, base + 22, 110, 32)
    platform(c, cx, base, 90, 26, 18, 0xE6E0D2, BLU, rim=YEL)
    back = m.bitmap(pil(s), (0, 0))
    s, c = canvas(W, H)
    rrect(c, cx - 18, 70, 36, base - 70, 6)
    paint(c, lin(c, cx - 18, 0, cx + 18, 0, [(0, shade(METAL, -0.3)), (0.45, shade(METAL, 0.5)), (1, shade(METAL, -0.4))]))
    for y in range(90, base - 20, 26):
        line(c, [(cx - 16, y), (cx + 16, y + 12)], 2, shade(METAL, -0.3), 0)
    c.move_to(cx - 30, 80); c.line_to(cx, 30); c.line_to(cx + 30, 80); c.close_path(); paint(c, lin(c, cx - 30, 0, cx + 30, 0, [(0, shade(RED, -0.2)), (0.5, shade(RED, 0.3)), (1, shade(RED, -0.3))]))
    line(c, [(cx, 30), (cx, 8)], 3, METAL, 1)
    column = m.bitmap(pil(s), (0, 0))
    tip_on = m.bitmap(bulbs(W, 40, [(cx, 8)], 0xFF4040, 5, 10), (0, 0))
    chase = [m.bitmap(bulbs(W, H, [(cx, y) for y in range(100 + 30 * k, base - 20, 90)], 0xFFE45C, 3.5, 6), (0, 0)) for k in range(3)]
    def ring(half):
        s, c = canvas(170, 90); rx, ry, y = 72, 20, 40
        c.save(); c.translate(85, y); c.scale(rx, ry)
        if half == 'back': c.arc_negative(0, 0, 1, 0, math.pi)
        else: c.arc(0, 0, 1, 0, math.pi)
        c.restore(); c.set_source_rgb(*OUT); c.set_line_width(14); c.stroke_preserve(); c.set_source_rgba(*hexc(YEL)); c.set_line_width(10); c.stroke()
        for k in range(10):
            a = 2 * math.pi * k / 10 + 0.3
            if (math.sin(a) > 0) != (half == 'front'): continue
            x, yy = 85 + rx * math.cos(a), y + ry * math.sin(a)
            rrect(c, x - 9, yy - 22, 18, 26, 5); paint(c, PAL[k % 8], 2)
            ell(c, x, yy - 28, 7, 7); paint(c, 0xFFD2A6, 1.8)
        return pil(s)
    rb = m.bitmap(ring('back'), (85, 40)); rf = m.bitmap(ring('front'), (85, 40))
    sign = m.bitmap(text_img('CHUTE LIBRE', 14, sw=3), (0, 0))
    F = 300; top, bot = 140, base - 40
    for f in range(F):
        if f < 150: y = bot - (bot - top) * (f / 150)                         # slow climb
        elif f < 190: y = top + 2 * math.sin(f)                               # wait (tiny shake)
        elif f < 214: y = top + (bot - top) * ((f - 190) / 24) ** 2           # free fall
        elif f < 250: y = bot - 30 * math.exp(-(f - 214) / 8) * abs(math.cos((f - 214) / 4))  # brake bounce
        else: y = bot
        items = [(1, back, mat(), 1.0), (2, rb, mat(tx=cx, ty=y), 1.0), (3, column, mat(), 1.0)]
        for k in range(3): items.append((4 + k, chase[k], mat(), 1.0 if (f // 5) % 3 == k else 0.25))
        items += [(8, rf, mat(tx=cx, ty=y), 1.0), (9, tip_on, mat(), 1.0 if (f // 15) % 2 else 0.2),
                  (10, sign, mat(tx=cx - sign.img.size[0] / 2, ty=base + 2), 1.0)]
        m.frame(items)
    return m, {'anchor': (cx, base + 8), 'busy': disc(2)}

# ================================================================== PIRATE SHIP
def pirate():
    W, H = 520, 470; px, py = 260, 90
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, px, 430, 230, 50)
    platform(c, px, 412, 200, 44, 18, 0xC8B48C, shade(0x8A5A3A, 0), rim=None)
    for dx in (-110, 110): line(c, [(px - 4, py), (px + dx - 20, 410)], 14, shade(0x8A5A3A, -0.3))
    back = m.bitmap(pil(s), (0, 0))
    s, c = canvas(400, 300); o = (200, 0)   # ship hanging 230 px below the pivot
    for dx in (-60, 60): line(c, [(200, 0), (200 + dx, 200)], 6, METAL, 1.5)
    c.move_to(40, 200); c.curve_to(80, 285, 320, 285, 360, 200); c.line_to(380, 180); c.line_to(20, 180); c.close_path()
    paint(c, lin(c, 0, 180, 0, 280, [(0, 0xB0703F), (1, 0x6B3D22)]), 3)
    for y in (205, 228, 250): line(c, [(50, y), (350, y)], 2, 0x5A321C, 0)
    for x in range(80, 330, 40): ell(c, x, 192, 6, 6); paint(c, 0x3A2A20, 1.5)
    line(c, [(200, 180), (200, 60)], 7, 0x6B3D22, 1.5)
    c.move_to(150, 70); c.curve_to(200, 60, 250, 70, 250, 70); c.line_to(258, 160); c.curve_to(200, 150, 150, 160, 142, 160); c.close_path()
    paint(c, lin(c, 142, 0, 258, 0, [(0, 0xF5F0E4), (1, 0xD9D0BC)]), 2.5)
    ell(c, 200, 112, 16, 14); paint(c, 0x2B2340, 0); ell(c, 194, 109, 4, 4); c.set_source_rgb(1, 1, 1); c.fill(); ell(c, 206, 109, 4, 4); c.fill()
    for hx in range(90, 320, 34):
        ell(c, hx, 172, 9, 9); paint(c, [0xFFD2A6, 0xC9F2C0, 0xFFC9E6, 0xCDE4FF][hx // 34 % 4], 2)
    ship = m.bitmap(pil(s), o)
    s, c = canvas(W, H)
    for dx in (-110, 110): line(c, [(px + 4, py), (px + dx + 20, 412)], 16, 0x9A6A44)
    ell(c, px, py, 14, 14); paint(c, rad(c, px - 4, py - 4, 0, 16, [(0, 0xFFFFFF), (1, METAL)]))
    rrect(c, px - 75, 400, 150, 30, 8); paint(c, lin(c, 0, 400, 0, 430, [(0, 0x3A2A20), (1, 0x1E1510)]))
    front = m.bitmap(pil(s), (0, 0))
    sign = m.bitmap(text_img('BATEAU PIRATE', 14, col=(255, 220, 120), sw=3), (0, 0))
    F = 150
    for f in range(F):
        a = 48 * math.sin(2 * math.pi * f / F)
        m.frame([(1, back, mat(), 1.0), (2, ship, mat(rot=a, tx=px, ty=py), 1.0), (3, front, mat(), 1.0),
                 (4, sign, mat(tx=px - sign.img.size[0] / 2, ty=405), 1.0)])
    return m, {'anchor': (px, 420), 'busy': disc(4)}

# ================================================================== TEACUPS
def teacups():
    W, H = 420, 300; cx, cy = 210, 215
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, cx, cy + 30, 200, 55)
    platform(c, cx, cy, 185, 52, 20, 0xFFE9F3, PNK, rim=0xFFFFFF)
    for k in range(12):
        a = 2 * math.pi * k / 12
        c.move_to(cx, cy); c.line_to(cx + 170 * math.cos(a), cy + 47 * math.sin(a)); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(3); c.stroke()
    back = m.bitmap(pil(s), (0, 0))
    s, c = canvas(W, H)
    c.move_to(cx - 30, cy); c.curve_to(cx - 34, cy - 60, cx + 34, cy - 60, cx + 30, cy); c.close_path(); paint(c, lin(c, cx - 30, 0, cx + 30, 0, [(0, shade(TEA, -0.2)), (0.4, shade(TEA, 0.5)), (1, shade(TEA, -0.3))]))
    ell(c, cx, cy - 52, 12, 6); paint(c, YEL, 2)
    c.move_to(cx + 28, cy - 24); c.curve_to(cx + 58, cy - 34, cx + 60, cy - 54, cx + 70, cy - 60); c.set_source_rgb(*OUT); c.set_line_width(9); c.stroke_preserve(); c.set_source_rgba(*hexc(TEA)); c.set_line_width(5); c.stroke()
    pot = m.bitmap(pil(s), (0, 0))
    cups = []
    for col in (RED, BLU, YEL, GRN):
        fr = []
        for i in range(8):
            s, c = canvas(110, 100); a = 2 * math.pi * i / 8; ox, oy = 55, 52
            hx, hy = ox + 44 * math.cos(a), oy + 6 + 10 * math.sin(a)
            def handle():
                ell(c, hx, hy, 9, 11); c.set_source_rgb(*OUT); c.set_line_width(8); c.stroke(); ell(c, hx, hy, 9, 11); c.set_source_rgba(*hexc(col)); c.set_line_width(4); c.stroke()
            if math.sin(a) < 0: handle()
            c.move_to(ox - 40, oy - 10); c.curve_to(ox - 40, oy + 40, ox + 40, oy + 40, ox + 40, oy - 10); c.close_path()
            paint(c, lin(c, ox - 40, 0, ox + 40, 0, [(0, shade(col, -0.25)), (0.35, shade(col, 0.45)), (1, shade(col, -0.35))]), 2.5)
            for d in range(4):
                b = a + d * math.pi / 2
                if math.cos(b) > -0.2: ell(c, ox + 30 * math.sin(b), oy + 10, 4, 4); c.set_source_rgba(1, 1, 1, 0.85); c.fill()
            ell(c, ox, oy - 10, 40, 11); paint(c, lin(c, 0, oy - 20, 0, oy, [(0, 0xFFFFFF), (1, 0xFBE3EE)]), 2.5)
            for hx2, hc in ((ox - 12, 0xFFD2A6), (ox + 12, 0xC9F2C0)):
                ell(c, hx2, oy - 18, 9, 9); paint(c, hc, 2)
            if math.sin(a) >= 0: handle()
            fr.append(m.bitmap(pil(s), (55, 85)))
        cups.append(fr)
    F = 160
    for f in range(F):
        items = [(1, back, mat(), 1.0)]
        cs = []
        for k in range(4):
            a = 2 * math.pi * (f / F + k / 4)
            x, y = cx + 115 * math.cos(a), cy + 30 * math.sin(a)
            spin = int((f * 8 * 3 / F + k * 2) % 8)
            cs.append((y, cups[k][spin], mat(tx=x, ty=y + 6)))
        cs.sort(key=lambda t: t[0]); d = 10; placed_pot = False
        for y, pic, mm in cs:
            if not placed_pot and y > cy: items.append((20, pot, mat(), 1.0)); placed_pot = True
            items.append((d if not placed_pot else d + 20, pic, mm, 1.0)); d += 1
        if not placed_pot: items.append((20, pot, mat(), 1.0))
        m.frame(items)
    return m, {'anchor': (cx, cy + 20), 'busy': disc(3)}

# ================================================================== FOUNTAIN
def fountain():
    W, H = 300, 260; cx, cy = 150, 200
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, cx, cy + 18, 140, 40)
    platform(c, cx, cy, 130, 38, 16, 0xBFD9E6, 0xE7E1D6)
    ell(c, cx, cy - 2, 112, 30); paint(c, rad(c, cx, cy - 6, 0, 112, [(0, 0x8FE3FF), (1, 0x2FA6D9)]), 2.5)
    rrect(c, cx - 10, cy - 70, 20, 70, 6); paint(c, lin(c, cx - 10, 0, cx + 10, 0, [(0, 0xBFB6A6), (0.5, 0xFFFFFF), (1, 0xA89F90)]))
    ell(c, cx, cy - 70, 40, 11); paint(c, lin(c, 0, cy - 81, 0, cy - 59, [(0, 0xFFFFFF), (1, 0xC9C2B4)]))
    ell(c, cx, cy - 72, 32, 7); paint(c, 0x7FD8F6, 1.5)
    base = m.bitmap(pil(s), (0, 0))
    waters = []
    rnd = random.Random(4)
    drops = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.7, 1.0), rnd.uniform(0, 1)) for _ in range(70)]
    for i in range(10):
        s, c = canvas(W, H)
        # central jet
        for k in range(6):
            yy = cy - 72 - 70 * (1 - ((k / 6 + i / 10) % 1) ** 2)
            ell(c, cx + rnd.uniform(-2, 2), yy, 5, 7); c.set_source_rgba(0.85, 0.97, 1, 0.9); c.fill()
        # falling arcs
        for a, sp, ph in drops:
            t = (ph + i / 10) % 1
            r = 15 + 85 * t * sp
            x = cx + r * math.cos(a); y = (cy - 74) + r * 0.27 * math.sin(a) - 60 * t + 130 * t * t
            if y > cy - 2 + 28 * math.sin(a) * (r / 112): continue
            ell(c, x, y, 3.2, 4.2); c.set_source_rgba(0.88, 0.97, 1, 0.95); c.fill_preserve(); c.set_source_rgba(0.2, 0.55, 0.8, 0.6); c.set_line_width(0.8); c.stroke()
        # ripples
        for k in range(3):
            t = (k / 3 + i / 10) % 1
            ell(c, cx, cy - 2, 30 + 70 * t, (30 + 70 * t) * 0.27); c.set_source_rgba(1, 1, 1, 0.7 * (1 - t)); c.set_line_width(2); c.stroke()
        waters.append(m.bitmap(pil(s), (0, 0)))
    for f in range(30):
        m.frame([(1, base, mat(), 1.0), (2, waters[f // 3 % 10], mat(), 1.0)])
    return m, {'anchor': (cx, cy + 6), 'busy': disc(3)}

# ================================================================== ENTRANCE ARCH
def entrance():
    W, H = 640, 400; base = 360
    m = Movie(W, H)
    s, c = canvas(W, H)
    for x in (110, 530):
        ground_shadow(c, x, base + 10, 60, 18)
        rrect(c, x - 34, 120, 68, base - 120, 10)
        c.save(); rrect(c, x - 34, 120, 68, base - 120, 10); c.clip()
        for k in range(-10, 30):
            y = 120 + k * 26
            poly(c, [(x - 40, y), (x + 40, y - 30), (x + 40, y - 16), (x - 40, y + 14)]); c.set_source_rgba(*hexc(RED if k % 2 else CRE)); c.fill()
        c.restore(); rrect(c, x - 34, 120, 68, base - 120, 10); c.set_source_rgb(*OUT); c.set_line_width(3); c.stroke()
        ell(c, x, 118, 44, 14); paint(c, YEL)
        ell(c, x, 86, 30, 30); paint(c, rad(c, x - 10, 76, 0, 34, [(0, 0xFFFFFF), (0.4, PNK), (1, shade(PUR, -0.1))]))
    # arch
    c.move_to(150, 150); c.curve_to(220, 20, 420, 20, 490, 150); c.line_to(490, 190); c.curve_to(420, 70, 220, 70, 150, 190); c.close_path()
    paint(c, lin(c, 0, 40, 0, 190, [(0, BLU), (1, shade(BLU, -0.35))]), 3)
    rrect(c, 180, 92, 280, 78, 20); paint(c, lin(c, 0, 92, 0, 170, [(0, shade(PUR, 0.2)), (1, shade(PUR, -0.3))]), 3)
    img = pil(s)
    t = text_img('FUNKY PARK', 40, col=(255, 232, 90), sw=5)
    img.alpha_composite(t, (320 - t.size[0] // 2, 108))
    arch = m.bitmap(img, (0, 0))
    pts = [(150 + 340 * u, 150 - 4 * 128 * u * (1 - u) * 0.98) for u in [k / 23 for k in range(24)]]
    pts = [(x, y + 6) for x, y in pts]
    ch = [m.bitmap(bulbs(W, H, pts[k::3], [0xFFE45C, 0xFF6FD8, 0x7FE7FF][k], 5, 8), (0, 0)) for k in range(3)]
    flags = []
    for i in range(6):
        s, c = canvas(90, 70); ph = 2 * math.pi * i / 6
        line(c, [(10, 66), (10, 4)], 3, METAL, 1.2)
        pts2 = [(11, 6)] + [(11 + x, 6 + 5 * math.sin(ph + x / 9)) for x in range(0, 60, 6)] + [(11 + x, 30 + 5 * math.sin(ph + x / 9)) for x in range(54, -1, -6)]
        poly(c, pts2); paint(c, lin(c, 11, 0, 71, 0, [(0, YEL), (1, ORA)]), 2)
        flags.append(m.bitmap(pil(s), (10, 66)))
    for f in range(36):
        it = [(1, arch, mat(), 1.0)]
        for k in range(3): it.append((2 + k, ch[k], mat(), 1.0 if (f // 4) % 3 == k else 0.25))
        it.append((6, flags[(f // 3) % 6], mat(tx=110, ty=60), 1.0)); it.append((7, flags[(f // 3 + 3) % 6], mat(tx=530, ty=60), 1.0))
        m.frame(it)
    return m, {'anchor': (320, base), 'busy': [(a, b) for a in range(-1, 2) for b in range(-1, 2)]}   # pillars only (set in layout)

# ================================================================== BOOTH (one per NPC room / shop)
def booth(label, c1, c2, icon=None):
    W, H = 170, 200; cx, base = 85, 182
    m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, cx, base + 4, 76, 20)
    # counter: front + side faces (iso box)
    poly(c, [(20, 120), (110, 150), (110, 182), (20, 152)]); paint(c, lin(c, 20, 0, 110, 0, [(0, shade(CRE, -0.05)), (1, shade(CRE, -0.15))]))
    poly(c, [(110, 150), (150, 130), (150, 162), (110, 182)]); paint(c, shade(CRE, -0.3))
    poly(c, [(20, 120), (60, 100), (150, 130), (110, 150)]); paint(c, shade(c2, 0.4))
    for k in range(4): poly(c, [(20 + k * 22.5, 128 + k * 7.5), (31 + k * 22.5, 132 + k * 7.5), (31 + k * 22.5, 160 + k * 7.5), (20 + k * 22.5, 156 + k * 7.5)]); c.set_source_rgba(*hexc(c1, 0.8)); c.fill()
    # poles
    for x, y in ((24, 120), (106, 148), (146, 130)): line(c, [(x, y), (x, y - 62)], 4, METAL, 1.2)
    # striped roof
    roof = [(8, 62), (60, 36), (162, 68), (110, 96)]
    poly(c, roof); paint(c, c1, 3, keep=False)
    c.save(); poly(c, roof); c.clip()
    for k in range(-2, 12):
        x = 8 + k * 18
        poly(c, [(x, 62 + k * 0), (x + 9, 58), (x + 9 + 102, 92), (x + 102, 96)]); c.set_source_rgba(*hexc(c2)); c.fill()
    c.restore(); poly(c, roof); c.set_source_rgb(*OUT); c.set_line_width(3); c.stroke()
    for k in range(6):   # scallops front edge
        x0, y0 = 8 + k * 17, 62 + k * 5.7
        c.move_to(x0, y0); c.curve_to(x0 + 2, y0 + 14, x0 + 15, y0 + 18, x0 + 17, y0 + 5.7); c.close_path(); paint(c, c1 if k % 2 else c2, 2)
    img = pil(s)
    # sign with the NPC / shop name
    words = label.split(' '); lines = []; cur = ''
    for w in words:
        if len(cur + ' ' + w) > 12 and cur: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    lines.append(cur); lines = lines[:2]
    sg = Image.new('RGBA', (150, 46)); d = ImageDraw.Draw(sg)
    d.rounded_rectangle([1, 1, 148, 44], 10, fill=(43, 35, 64, 235), outline=(255, 255, 255, 255), width=2)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13 if len(lines) > 1 else 15)
    for i, l in enumerate(lines):
        y = 23 + (i - (len(lines) - 1) / 2) * 16
        d.text((75, y), l, font=f, fill=(255, 232, 90), anchor='mm')
    img.alpha_composite(sg, (10, 4))
    body = m.bitmap(img, (0, 0))
    lb = [(14 + k * 18.5, 60 + k * 6.3 + 18) for k in range(8)]
    la = m.bitmap(bulbs(W, H, lb[::2], 0xFFE45C, 3.2, 5), (0, 0)); lbb = m.bitmap(bulbs(W, H, lb[1::2], 0xFF6FD8, 3.2, 5), (0, 0))
    for f in range(24):
        bl = (f // 6) % 2
        m.frame([(1, body, mat(), 1.0), (2, la, mat(), 1.0 if bl else 0.3), (3, lbb, mat(), 0.3 if bl else 1.0)])
    return m, {'anchor': (cx, base - 6), 'busy': [(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1)]}

# ================================================================== small decor
def lamp():
    W, H = 60, 190; m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, 30, 182, 20, 6)
    line(c, [(30, 180), (30, 40)], 6, 0x3B4660, 1.5)
    ell(c, 30, 180, 12, 5); paint(c, 0x3B4660, 2)
    c.move_to(14, 40); c.line_to(46, 40); c.line_to(40, 22); c.line_to(20, 22); c.close_path(); paint(c, 0x3B4660, 2)
    ell(c, 30, 32, 9, 9); paint(c, 0xFFF3B0, 1.5)
    body = m.bitmap(pil(s), (0, 0))
    halo = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(halo); d.ellipse([10, 12, 50, 52], fill=(255, 235, 150, 160))
    halo = halo.filter(ImageFilter.GaussianBlur(9)); hb = m.bitmap(halo, (0, 0))
    for f in range(40):
        m.frame([(1, body, mat(), 1.0), (2, hb, mat(), 0.55 + 0.45 * math.sin(2 * math.pi * f / 40))])
    return m, {'anchor': (30, 180), 'busy': [(0, 0)]}

def tree(seed=1):
    W, H = 170, 220; m = Movie(W, H); rnd = random.Random(seed)
    s, c = canvas(W, H)
    ground_shadow(c, 85, 208, 60, 16)
    c.move_to(76, 210); c.curve_to(80, 160, 74, 130, 82, 110); c.line_to(92, 110); c.curve_to(96, 140, 92, 170, 98, 210); c.close_path()
    paint(c, lin(c, 74, 0, 98, 0, [(0, 0x7A4A2A), (1, 0x4E2E1A)]), 2.5)
    trunk = m.bitmap(pil(s), (0, 0))
    s, c = canvas(W, 160)
    blobs = [(85, 70, 62), (45, 85, 38), (125, 85, 38), (65, 45, 36), (105, 45, 36), (85, 100, 44)]
    base = [0x3FAE4A, 0x56C25E, 0x2E9640][seed % 3]
    for x, y, r in blobs:
        ell(c, x, y, r, r * 0.85); paint(c, rad(c, x - r * 0.35, y - r * 0.4, 0, r * 1.2, [(0, shade(base, 0.45)), (1, shade(base, -0.25))]), 3)
    for _ in range(9):
        x, y = rnd.uniform(35, 135), rnd.uniform(30, 110)
        ell(c, x, y, 5, 5); paint(c, [RED, YEL, PNK][rnd.randrange(3)], 1.5)
    crown = m.bitmap(pil(s), (85, 140))
    for f in range(60):
        k = 0.035 * math.sin(2 * math.pi * f / 60 + seed)
        m.frame([(1, trunk, mat(), 1.0), (2, crown, mat(skx=k, tx=85, ty=140), 1.0)])
    return m, {'anchor': (85, 208), 'busy': [(0, 0), (1, 0), (0, 1), (1, 1)]}

def balloons():
    W, H = 150, 250; m = Movie(W, H)
    s, c = canvas(W, H)
    ground_shadow(c, 75, 240, 36, 10)
    rrect(c, 52, 200, 46, 40, 8); paint(c, lin(c, 0, 200, 0, 240, [(0, RED), (1, shade(RED, -0.3))]))
    ell(c, 62, 240, 7, 7); paint(c, 0x444444, 1.5); ell(c, 90, 240, 7, 7); paint(c, 0x444444, 1.5)
    cart = m.bitmap(pil(s), (0, 0))
    bs = []
    for i, col in enumerate((RED, YEL, BLU, PNK, GRN, PUR)):
        s, c = canvas(50, 160)
        c.move_to(25, 52); c.curve_to(30, 90, 18, 120, 25, 158); c.set_source_rgba(*OUT, 0.8); c.set_line_width(1.2); c.stroke()
        ell(c, 25, 28, 21, 25); paint(c, rad(c, 18, 18, 0, 30, [(0, shade(col, 0.6)), (0.5, col), (1, shade(col, -0.3))]), 2.5)
        poly(c, [(21, 54), (29, 54), (25, 49)]); paint(c, col, 1.5)
        bs.append(m.bitmap(pil(s), (25, 158)))
    pos = [(52, 200, -14), (62, 200, -5), (72, 200, 4), (82, 200, 12), (92, 200, 20), (98, 200, 28)]
    for f in range(60):
        it = [(1, cart, mat(), 1.0)]
        for k, (x, y, r) in enumerate(pos):
            it.append((2 + k, bs[k], mat(rot=r * 0.6 + 4 * math.sin(2 * math.pi * f / 60 + k), tx=x + 8, ty=y), 1.0))
        m.frame(it)
    return m, {'anchor': (75, 236), 'busy': [(0, 0), (1, 0)]}
