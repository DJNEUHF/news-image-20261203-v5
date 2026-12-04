#!/usr/bin/env python3
"""News image v5 — "The World in One Day" (Thursday 3 December 2026).

Draws a 1024x1024 news poster with PIL only. Deterministic: no random,
no network, no clock. Output: argv[1] or MAKEFUN_OUTPUT_DIR/entry.png
or the default entry.png in the current directory.

Layout contract: LAYOUT-V5.md (v3 content density — 32 stories, 12
regions — plus v4's simplified scenes). This file is written by worker A:
skeleton, helpers, header, timeline, 3 big cards, and a runnable main()
that draws only those parts for now; workers B/C add the small-card grid,
number strip, map, ALSO list and footer by inserting new calls.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- constants
W, H = 1024, 1024
BG = (248, 246, 240)          # paper
HEADER = (18, 32, 62)         # deep blue
GOLD = (255, 210, 63)
CARD = (255, 255, 255)
CARD_EDGE = (210, 205, 195)
INK = (25, 25, 25)
SUB = (70, 70, 70)
FOOT = (120, 115, 105)
CONFIRMED = (18, 120, 90)     # green
REPORTED = (180, 110, 20)     # amber
WHY = (110, 60, 140)          # deep purple-grey for "Why it matters" text
EVENT_LABEL = (146, 100, 0)   # timeline event labels
TIMELINE_LINE = (190, 185, 175)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
FONT_REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")

# Region colours (eyebrow region names).
REGION_COLORS = {
    "EUROPE": (18, 32, 62),
    "EAST ASIA": (178, 34, 34),
    "SOUTH ASIA": (204, 120, 0),
    "PACIFIC": (0, 130, 150),
    "MIDDLE EAST": (120, 70, 10),
    "LEBANON": (110, 60, 140),
    "WEST AFRICA": (160, 120, 0),
    "CENTRAL AFRICA": (40, 120, 60),
    "NORTH AMERICA": (40, 80, 180),
    "CANADA": (200, 50, 80),
    "TECH": (80, 80, 80),
    "SPACE": (60, 40, 110),
    "CLIMATE": (20, 120, 100),
    "CULTURE": (190, 60, 140),
}

_FONT_CACHE = {}


def F(size, bold=False):
    """Font loader with a small cache. No oblique font exists — never italic."""
    key = (size, bold)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(
            FONT_BOLD if bold else FONT_REG, size
        )
    return _FONT_CACHE[key]


def wrap(text, font, max_w):
    """Word-wrap `text` to fit `max_w` pixels, measured with font.getlength.

    Returns a list of lines. A single word longer than max_w is kept whole
    on its own line (callers truncate by line count instead).
    """
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            trial = cur + " " + word
            if font.getlength(trial) <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def _truncate(text, font, max_w):
    """Shorten `text` with a trailing ellipsis so it fits max_w pixels."""
    if font.getlength(text) <= max_w:
        return text
    ell = "…"
    while text and font.getlength(text + ell) > max_w:
        text = text[:-1]
    return text + ell


def tag_chip(d, x, y, status):
    """Draw a status badge at (x, y); width is measured from the text.

    `x` is the badge's right edge (the caller passes the card's right edge
    minus 4). Returns the badge's left x so callers can reserve space.
    """
    label = status.upper()
    font = F(9, True)
    tw = font.getlength(label)
    bw = int(tw) + 16
    bh = 15
    bx = int(x - bw)
    fill = CONFIRMED if status.upper() == "CONFIRMED" else REPORTED
    d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=7, fill=fill)
    d.text((bx + 8, y + 3), label, font=font, fill=(255, 255, 255))
    return bx


def eyebrow(d, x, y, region, stamp):
    """Draw the region eyebrow: region name in its region colour (bold)
    + ' · ' + timestamp in SUB, all at F(9). Truncates instead of wrapping.
    """
    color = REGION_COLORS.get(region.upper(), SUB)
    font_b = F(9, True)
    font_r = F(9)
    region_txt = region.upper()
    sep = " · "
    d.text((x, y), region_txt, font=font_b, fill=color)
    x2 = x + font_b.getlength(region_txt)
    d.text((x2, y), sep, font=font_r, fill=SUB)
    x3 = x2 + font_r.getlength(sep)
    max_stamp_w = W - 24 - x3
    stamp_txt = _truncate(stamp, font_r, max_stamp_w)
    d.text((x3, y), stamp_txt, font=font_r, fill=SUB)


# ---------------------------------------------------------------- header
def draw_header(d):
    """Header band y 0-92, deep blue."""
    d.rectangle([0, 0, W, 92], fill=HEADER)
    d.text((24, 10), "THE WORLD IN ONE DAY", font=F(36, True),
           fill=(255, 255, 255))
    date_txt = "Thursday 3 December 2026"
    d.text((1000 - F(14, True).getlength(date_txt), 16), date_txt,
           font=F(14, True), fill=(255, 255, 255))
    d.text((24, 58),
           "32 stories, 12 regions — Kyiv counts 25 dead, Kim ends Beijing "
           "visit, November breaks 2°C",
           font=F(14, True), fill=GOLD)


# ---------------------------------------------------------------- timeline
def draw_timeline(d):
    """Timeline y 100-130: line, 5 time dots, 4 event gold dots."""
    d.line([(24, 114), (1000, 114)], fill=TIMELINE_LINE, width=2)
    times = [(24, "00:00"), (268, "06:00"), (512, "12:00"),
             (756, "18:00"), (1000, "24:00 UTC")]
    for tx, label in times:
        d.ellipse([tx - 5, 109, tx + 5, 119], fill=HEADER)
        font = F(11)
        tw = font.getlength(label)
        lx = tx - tw / 2
        # Edge clamp (same principle as the event labels above): the 24:00
        # dot sits at x=1000, so a centred label would run off the canvas.
        lx = max(0, min(lx, 1024 - tw))
        d.text((lx, 122), label, font=font, fill=INK)
    d.text((1000 - F(10).getlength("ALL TIMES UTC"), 100),
           "ALL TIMES UTC", font=F(10), fill=SUB)
    events = [
        (45, "KYIV STRIKES"),
        (146, "KIM HEADS HOME"),
        (634, "HUANG HEARING"),
        (847, "CLIPPER FLYBY"),
    ]
    for ex, label in events:
        d.ellipse([ex - 6, 108, ex + 6, 120], fill=GOLD,
                  outline=EVENT_LABEL, width=1)
        font = F(9, True)
        tw = font.getlength(label)
        lx = ex - tw / 2
        lx = max(24, min(lx, 1000 - tw))  # clamp so edge labels never overflow
        d.text((lx, 100), label, font=font, fill=EVENT_LABEL)


# ---------------------------------------------------------------- big-card scenes
def scene_kyiv(d, x, y, w, h):
    """Kyiv skyline + drone + smoke/flames. Sky 0-68, ground 68-104."""
    d.rectangle([x, y, x + w, y + 68], fill=(16, 24, 48))
    d.rectangle([x, y + 68, x + w, y + h], fill=(8, 8, 12))
    # Moon.
    d.ellipse([x + w - 52, y + 10, x + w - 30, y + 32], fill=(240, 235, 200))
    # Smoke behind the skyline (grey ellipses).
    for sx, sy, sw, sh in [(x + 30, y + 18, 70, 26), (x + 78, y + 8, 84, 30),
                           (x + 150, y + 22, 64, 22), (x + 205, y + 12, 78, 28)]:
        d.ellipse([sx, sy, sx + sw, sy + sh], fill=(110, 110, 125))
    # Skyline silhouette: rectangles, polygon roofs, one dome.
    base = y + 68
    for bx, bw, bh in [(x + 6, 34, 40), (x + 46, 26, 52), (x + 78, 30, 34),
                       (x + 114, 38, 48), (x + 158, 24, 58), (x + 188, 34, 42),
                       (x + 228, 30, 50), (x + 264, 26, 36), (x + 296, 24, 44)]:
        d.rectangle([bx, base - bh, bx + bw, base], fill=(22, 22, 34))
    d.polygon([(x + 46, base - 52), (x + 59, base - 64), (x + 72, base - 52)],
              fill=(22, 22, 34))
    d.ellipse([x + 114, base - 60, x + 152, base - 44], fill=(22, 22, 34))
    # Lit windows.
    for wx, wy in [(x + 14, base - 30), (x + 54, base - 40), (x + 122, base - 28),
                   (x + 166, base - 46), (x + 236, base - 36), (x + 272, base - 24),
                   (x + 304, base - 32)]:
        d.rectangle([wx, wy, wx + 5, wy + 7], fill=(255, 210, 63))
    # Flames at ground level (orange/yellow triangles).
    for fx in [x + 88, x + 168, x + 250]:
        d.polygon([(fx, base), (fx + 12, base - 22), (fx + 24, base)],
                  fill=(230, 90, 20))
        d.polygon([(fx + 6, base), (fx + 12, base - 12), (fx + 18, base)],
                  fill=(255, 210, 63))
    # Drone silhouette + strike streaks.
    dx, dy = x + 216, y + 30
    d.rectangle([dx, dy, dx + 22, dy + 5], fill=(10, 10, 14))
    d.line([(dx - 6, dy + 2), (dx + 28, dy + 2)], fill=(10, 10, 14), width=2)
    d.ellipse([dx + 8, dy + 6, dx + 14, dy + 12], fill=(10, 10, 14))
    d.line([(x + 250, y + 12), (x + 268, y + 44)], fill=(255, 210, 63), width=2)
    d.line([(x + 120, y + 6), (x + 132, y + 30)], fill=(255, 210, 63), width=2)


def scene_train(d, x, y, w, h):
    """Green train crossing mountains, two small flags. Sky 0-46."""
    d.rectangle([x, y, x + w, y + 46], fill=(170, 210, 235))
    d.ellipse([x + w - 46, y + 8, x + w - 22, y + 32], fill=(255, 225, 90))
    # Distant mountains, then near mountains (overlapping polygons).
    d.polygon([(x, y + 46), (x + 70, y + 12), (x + 140, y + 46)],
              fill=(150, 175, 200))
    d.polygon([(x + 120, y + 46), (x + 210, y + 8), (x + 300, y + 46)],
              fill=(150, 175, 200))
    d.polygon([(x, y + 46), (x + 110, y + 22), (x + 200, y + 46), (x, y + 46)],
              fill=(110, 140, 165))
    d.polygon([(x + 180, y + 46), (x + 270, y + 18), (x + w, y + 46)],
              fill=(110, 140, 165))
    # Snow caps.
    d.polygon([(x + 62, y + 18), (x + 70, y + 12), (x + 78, y + 18)],
              fill=(255, 255, 255))
    d.polygon([(x + 202, y + 14), (x + 210, y + 8), (x + 218, y + 14)],
              fill=(255, 255, 255))
    # Green ground strip + track.
    d.rectangle([x, y + 76, x + w, y + h], fill=(60, 130, 70))
    d.line([(x, y + 84), (x + w, y + 84)], fill=(60, 60, 60), width=3)
    # Green train: body, windows, wheels.
    tx, ty = x + 30, y + 52
    d.rectangle([tx, ty, tx + 220, ty + 32], fill=(18, 120, 90))
    d.rectangle([tx, ty, tx + 220, ty + 8], fill=(30, 150, 110))
    for i in range(6):
        d.rectangle([tx + 12 + i * 34, ty + 12, tx + 34 + i * 34, ty + 26],
                    fill=(220, 240, 245))
    for wx in [tx + 18, tx + 84, tx + 150, tx + 216]:
        d.ellipse([wx, ty + 32, wx + 14, ty + 42], fill=(30, 30, 30))
    # Two small flags in the foreground.
    for fx, color in [(x + 268, (178, 34, 34)), (x + 296, (178, 34, 34))]:
        d.line([(fx, y + 66), (fx, y + 96)], fill=(60, 60, 60), width=2)
        d.rectangle([fx, y + 66, fx + 20, y + 76], fill=color)
        for sy in (y + 68, y + 73):
            d.ellipse([fx + 3, sy, fx + 7, sy + 3], fill=(255, 210, 63))


def scene_climate(d, x, y, w, h):
    """Temperature bar chart: 2.05°C bar highlighted, red 2°C line."""
    d.rectangle([x, y, x + w, y + 28], fill=(170, 210, 235))
    d.rectangle([x, y + 28, x + w, y + h], fill=(245, 243, 238))
    # Bars: monthly anomalies, last bar (Nov) is the 2.05°C record.
    base = y + 96
    bars = [(x + 18, 22), (x + 58, 30), (x + 98, 26), (x + 138, 38),
            (x + 178, 34), (x + 218, 46), (x + 258, 58)]
    for bx, bh in bars[:-1]:
        d.rectangle([bx, base - bh, bx + 28, base], fill=(120, 170, 200))
    # Highlighted November bar (orange/red).
    bx, bh = bars[-1]
    d.rectangle([bx, base - bh, bx + 28, base], fill=(220, 80, 30))
    # Red 2°C threshold line across the chart (at the height of the bar row).
    line_y = base - 52
    d.line([(x + 10, line_y), (x + w - 10, line_y)], fill=(200, 30, 30),
           width=3)
    d.text((x + 12, line_y - 14), "2°C line", font=F(9, True),
           fill=(200, 30, 30))
    # 2.05°C badge above the highlighted bar.
    badge = "2.05°C"
    font = F(10, True)
    tw = font.getlength(badge)
    bx0 = min(bx - 4, x + w - int(tw) - 14)
    d.rounded_rectangle([bx0, y + 34, bx0 + int(tw) + 12, y + 50], radius=6,
                        fill=(200, 30, 30))
    d.text((bx0 + 6, y + 37), badge, font=font, fill=(255, 255, 255))
    # Axis baseline.
    d.line([(x + 10, base), (x + w - 10, base)], fill=(120, 115, 105), width=2)


# ---------------------------------------------------------------- small-card scenes
# v4 simplified style: flat geometry + 1-2 key elements inside the
# 192x28 scene strip only. Scene art keeps clear of the top-right corner
# (the mini status badge sits there, right edge x+192-4, y0+3..y0+15).
def scene_court(d, x, y, w, h):
    """Courthouse pediment + columns (centre) + gavel (bottom-left)."""
    d.rectangle([x, y, x + w, y + h], fill=(235, 238, 245))
    d.polygon([(x + 75, y + 9), (x + 135, y + 9), (x + 105, y + 1)],
              fill=(18, 32, 62))
    for cx in (x + 82, x + 98, x + 114):
        d.rectangle([cx, y + 10, cx + 6, y + 23], fill=(240, 235, 220))
    d.rectangle([x + 72, y + 23, x + 138, y + 27], fill=(18, 32, 62))
    d.line([(x + 18, y + 25), (x + 38, y + 13)], fill=(120, 70, 20), width=3)
    d.polygon([(x + 36, y + 15), (x + 48, y + 9), (x + 54, y + 15),
               (x + 42, y + 21)], fill=(120, 70, 20))
    d.rectangle([x + 14, y + 24, x + 30, y + 27], fill=(90, 50, 15))


def scene_chip(d, x, y, w, h):
    """Dark chip square with gold pins on all four sides."""
    d.rectangle([x, y, x + w, y + h], fill=(232, 234, 238))
    cx = x + 96
    d.rectangle([cx - 18, y + 6, cx + 18, y + 22], fill=(60, 60, 70))
    d.rectangle([cx - 8, y + 10, cx + 8, y + 18], fill=(120, 130, 150))
    pin = (200, 160, 60)
    for py in (y + 8, y + 13, y + 18):
        d.line([(cx - 26, py), (cx - 18, py)], fill=pin, width=2)
        d.line([(cx + 18, py), (cx + 26, py)], fill=pin, width=2)
    for px in (cx - 12, cx - 2, cx + 8):
        d.line([(px, y + 1), (px, y + 6)], fill=pin, width=2)
        d.line([(px, y + 22), (px, y + 27)], fill=pin, width=2)


def scene_riyadh(d, x, y, w, h):
    """Grey tower silhouettes (left) + orange debris arc falling (centre)."""
    d.rectangle([x, y, x + w, y + h], fill=(245, 225, 190))
    for bx, bw, bh in [(x + 8, 18, 16), (x + 30, 16, 22), (x + 50, 14, 12)]:
        d.rectangle([bx, y + 28 - bh, bx + bw, y + 28], fill=(70, 70, 80))
    pts = []
    for i in range(11):
        t = i / 10.0
        pts.append((x + 122 - 42 * t, y + 2 + 20 * t * t))
    d.line(pts, fill=(220, 80, 30), width=3, joint="curve")
    d.ellipse([x + 76, y + 20, x + 84, y + 28], fill=(255, 180, 60))


def scene_boat(d, x, y, w, h):
    """Capsized dark-blue boat above two teal wave arcs."""
    d.rectangle([x, y, x + w, y + h], fill=(200, 225, 240))
    d.polygon([(x + 70, y + 14), (x + 122, y + 14), (x + 112, y + 22),
               (x + 80, y + 22)], fill=(20, 50, 90))
    d.polygon([(x + 88, y + 14), (x + 96, y + 5), (x + 104, y + 14)],
              fill=(20, 50, 90))
    d.arc([x + 28, y + 14, x + 92, y + 26], 0, 180, fill=(0, 130, 150),
          width=2)
    d.arc([x + 100, y + 14, x + 164, y + 26], 0, 180, fill=(0, 130, 150),
          width=2)


def scene_knesset(d, x, y, w, h):
    """Gold dome on a grey base + small red flag at the left."""
    d.rectangle([x, y, x + w, y + h], fill=(240, 236, 228))
    d.line([(x + 62, y + 4), (x + 62, y + 26)], fill=(60, 60, 60), width=2)
    d.rectangle([x + 46, y + 5, x + 62, y + 12], fill=(178, 34, 34))
    d.ellipse([x + 72, y + 0, x + 108, y + 20], fill=(200, 160, 60))
    d.rectangle([x + 66, y + 14, x + 114, y + 27], fill=(200, 200, 195))
    for cx in (x + 74, x + 86, x + 98):
        d.rectangle([cx, y + 17, cx + 4, y + 24], fill=(120, 120, 115))


def scene_laptop(d, x, y, w, h):
    """Dark laptop with a yellow warning triangle on its screen."""
    d.rectangle([x, y, x + w, y + h], fill=(235, 238, 242))
    d.rectangle([x + 66, y + 3, x + 126, y + 21], fill=(50, 55, 65))
    d.rectangle([x + 70, y + 6, x + 122, y + 18], fill=(200, 220, 235))
    d.polygon([(x + 58, y + 21), (x + 134, y + 21), (x + 140, y + 26),
               (x + 52, y + 26)], fill=(120, 125, 135))
    d.polygon([(x + 96, y + 17), (x + 88, y + 8), (x + 104, y + 8)],
              fill=(255, 210, 0))
    d.line([(x + 96, y + 10), (x + 96, y + 14)], fill=(40, 40, 40), width=2)
    d.ellipse([x + 95, y + 15, x + 97, y + 17], fill=(40, 40, 40))


def scene_gemini(d, x, y, w, h):
    """Bright yellow four-point star with orange-gold rays on dark navy."""
    d.rectangle([x, y, x + w, y + h], fill=(30, 40, 80))
    cx, cy = x + 96, y + 13
    d.polygon([(cx, cy - 11), (cx + 4, cy - 4), (cx + 12, cy),
               (cx + 4, cy + 4), (cx, cy + 11), (cx - 4, cy + 4),
               (cx - 12, cy), (cx - 4, cy - 4)], fill=(255, 215, 0))
    ray = (255, 170, 40)
    d.line([(x + 70, cy), (x + 80, cy)], fill=ray, width=2)
    d.line([(x + 112, cy), (x + 122, cy)], fill=ray, width=2)
    for sx, sy in [(x + 58, y + 6), (x + 136, y + 20)]:
        d.polygon([(sx, sy - 4), (sx + 2, sy - 1), (sx + 5, sy),
                   (sx + 2, sy + 1), (sx, sy + 4), (sx - 2, sy + 1),
                   (sx - 5, sy), (sx - 2, sy - 1)], fill=(255, 230, 120))


def scene_music(d, x, y, w, h):
    """Purple-red eighth note + cyan headphone arc (left)."""
    d.rectangle([x, y, x + w, y + h], fill=(245, 235, 245))
    d.arc([x + 30, y + 10, x + 74, y + 30], 180, 360, fill=(0, 150, 180),
          width=3)
    d.rectangle([x + 28, y + 20, x + 36, y + 26], fill=(0, 150, 180))
    d.rectangle([x + 68, y + 20, x + 76, y + 26], fill=(0, 150, 180))
    d.ellipse([x + 88, y + 16, x + 100, y + 24], fill=(190, 60, 140))
    d.line([(x + 98, y + 16), (x + 98, y + 4)], fill=(190, 60, 140), width=3)
    d.polygon([(x + 98, y + 4), (x + 112, y + 8), (x + 98, y + 12)],
              fill=(190, 60, 140))


def scene_flood(d, x, y, w, h):
    """Small house with its base surrounded by blue flood water."""
    d.rectangle([x, y, x + w, y + h], fill=(210, 225, 240))
    d.polygon([(x + 90, y + 2), (x + 68, y + 12), (x + 112, y + 12)],
              fill=(150, 100, 60))
    d.rectangle([x + 74, y + 12, x + 106, y + 22], fill=(240, 230, 210))
    d.rectangle([x + 86, y + 14, x + 94, y + 20], fill=(60, 60, 70))
    d.rectangle([x, y + 20, x + w, y + 28], fill=(60, 130, 200))
    d.arc([x + 18, y + 18, x + 54, y + 28], 180, 360, fill=(200, 230, 250),
          width=2)
    d.arc([x + 128, y + 18, x + 164, y + 28], 180, 360, fill=(200, 230, 250),
          width=2)


def scene_tent(d, x, y, w, h):
    """Orange tent + blue rain slashes on both sides."""
    d.rectangle([x, y, x + w, y + h], fill=(240, 238, 230))
    d.polygon([(x + 70, y + 24), (x + 110, y + 24), (x + 90, y + 6)],
              fill=(230, 120, 40))
    d.polygon([(x + 84, y + 24), (x + 96, y + 24), (x + 90, y + 14)],
              fill=(180, 80, 20))
    rain = (60, 120, 200)
    for rx, ry in [(x + 30, y + 4), (x + 44, y + 8), (x + 56, y + 2),
                   (x + 118, y + 6)]:
        d.line([(rx, ry), (rx - 4, ry + 6)], fill=rain, width=2)


def scene_clipper(d, x, y, w, h):
    """Silver satellite with blue panels (left) + small blue Earth (right)."""
    d.rectangle([x, y, x + w, y + h], fill=(20, 25, 50))
    d.rectangle([x + 8, y + 12, x + 28, y + 16], fill=(60, 90, 180))
    d.rectangle([x + 60, y + 12, x + 80, y + 16], fill=(60, 90, 180))
    d.rectangle([x + 30, y + 10, x + 58, y + 18], fill=(180, 185, 195))
    d.rectangle([x + 40, y + 12, x + 48, y + 16], fill=(120, 125, 135))
    for i in range(5):
        dx = x + 86 + i * 9
        dy = y + 14 + (i - 2) * 1
        d.ellipse([dx, dy, dx + 2, dy + 2], fill=(255, 210, 63))
    d.ellipse([x + 155, y + 16, x + 173, y + 28], fill=(40, 90, 200))
    d.ellipse([x + 161, y + 19, x + 167, y + 25], fill=(60, 140, 90))


def scene_drought(d, x, y, w, h):
    """Orange-red sun (top-left) + ochre cracked earth below."""
    d.rectangle([x, y, x + w, y + h], fill=(245, 235, 210))
    d.rectangle([x, y + 16, x + w, y + 28], fill=(200, 160, 90))
    crack = (120, 70, 30)
    for pts in [[(x + 70, y + 28), (x + 76, y + 22), (x + 72, y + 18)],
                [(x + 110, y + 28), (x + 106, y + 23), (x + 114, y + 19)],
                [(x + 150, y + 28), (x + 156, y + 22), (x + 152, y + 18)],
                [(x + 90, y + 28), (x + 88, y + 24), (x + 94, y + 20)]]:
        d.line(pts, fill=crack, width=2, joint="curve")
    sun = (230, 90, 30)
    d.ellipse([x + 12, y + 2, x + 30, y + 20], fill=sun)
    for sx, sy, ex, ey in [(x + 2, y + 11, x + 8, y + 11),
                           (x + 34, y + 11, x + 40, y + 11),
                           (x + 10, y + 20, x + 6, y + 24),
                           (x + 32, y + 20, x + 36, y + 24),
                           (x + 21, y + 22, x + 21, y + 26)]:
        d.line([(sx, sy), (ex, ey)], fill=sun, width=2)


def scene_houses_alert(d, x, y, w, h):
    """Grey-white house (left) + red alert block with '!' (right)."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 230))
    d.polygon([(x + 44, y + 10), (x + 92, y + 10), (x + 68, y + 2)],
              fill=(90, 90, 95))
    d.rectangle([x + 48, y + 10, x + 88, y + 26], fill=(220, 220, 215))
    d.rectangle([x + 64, y + 18, x + 72, y + 26], fill=(70, 70, 75))
    d.rectangle([x + 100, y + 6, x + 122, y + 24], fill=(200, 40, 40))
    d.line([(x + 111, y + 9), (x + 111, y + 16)], fill=(255, 255, 255),
           width=3)
    d.ellipse([x + 109, y + 18, x + 113, y + 22], fill=(255, 255, 255))


def scene_un(d, x, y, w, h):
    """Gold balance scales (left) + grey UN slab building (right)."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 238, 240))
    gold = (200, 160, 60)
    d.line([(x + 45, y + 8), (x + 45, y + 24)], fill=gold, width=2)
    d.line([(x + 32, y + 8), (x + 58, y + 8)], fill=gold, width=2)
    d.polygon([(x + 28, y + 10), (x + 36, y + 10), (x + 32, y + 16)],
              fill=gold)
    d.polygon([(x + 54, y + 10), (x + 62, y + 10), (x + 58, y + 16)],
              fill=gold)
    d.line([(x + 38, y + 24), (x + 52, y + 24)], fill=gold, width=2)
    d.rectangle([x + 78, y + 6, x + 120, y + 26], fill=(200, 205, 210))
    for wx in (x + 84, x + 94, x + 104, x + 114):
        d.rectangle([wx, y + 10, wx + 4, y + 22], fill=(120, 130, 145))


# ---------------------------------------------------------------- big cards
BIG_CARDS = [
    {
        "region": "EUROPE", "stamp": "2–3 DEC OVERNIGHT",
        "title": "Kyiv counts 25 dead in Russian strikes",
        "body": "German Embassy damaged; Kharkiv bus strike kills 6. Rubio "
                "warns the war risks spreading.",
        "why": "War risks spreading beyond Ukraine",
        "source": "BBC / Al Jazeera", "status": "CONFIRMED",
        "scene": scene_kyiv,
    },
    {
        "region": "EAST ASIA", "stamp": "3 DEC MORNING",
        "title": "Kim ends Beijing visit, heads home",
        "body": "State visit ends as Kim heads home by train; China calls "
                "ties 'strengthened'.",
        "why": "Ties 'strengthened' as visit ends",
        "source": "Japan Times", "status": "CONFIRMED",
        "scene": scene_train,
    },
    {
        "region": "CLIMATE", "stamp": "2–3 DEC",
        "title": "November breaks the 2°C line",
        "body": "2.05°C above pre-industrial, a first for any month; Nov 28 "
                "hit 2.3°C amid a strong El Niño.",
        "why": "First month ever past the 2°C line",
        "source": "Copernicus / AFP", "status": "CONFIRMED",
        "scene": scene_climate,
    },
]

BIG_X = [16, 349, 682]
BIG_W = 325
BIG_Y = 136
BIG_H = 222


def draw_big_card(d, x, card):
    """One big card: y 136-358, 325x222. Scene 325x104, then text rows."""
    y0 = BIG_Y
    d.rectangle([x, y0, x + BIG_W, y0 + BIG_H], fill=CARD,
                outline=CARD_EDGE, width=1)
    card["scene"](d, x, y0, BIG_W, 104)
    # Eyebrow y=242.
    eyebrow(d, x + 12, 242, card["region"], card["stamp"])
    # Title F(16,True), max 2 lines from y=257, line height 19.
    title_font = F(16, True)
    title_lines = wrap(card["title"], title_font, BIG_W - 24)[:2]
    ty = 257
    for line in title_lines:
        d.text((x + 12, ty), line, font=title_font, fill=INK)
        ty += 19
    # Body F(12), max 2 lines from y=297, line height 14.
    body_font = F(12)
    body_lines = wrap(card["body"], body_font, BIG_W - 24)[:2]
    by = 297
    for line in body_lines:
        d.text((x + 12, by), line, font=body_font, fill=SUB)
        by += 14
    # Why y=327: bold prefix + purple text, one line, truncated to the
    # full card width (text may run to the card's right edge - 8).
    # The badge sits at y=341, below the Why row (y 327-340), so the
    # two never overlap vertically and no horizontal room needs to be
    # reserved for the badge. Truncating at right edge - 74 clipped
    # all three Why lines in practice (prefix ~101px leaves only
    # ~138px, but the three Why bodies need 177-199px).
    why_prefix = "Why it matters: "
    pf = F(11, True)
    wf = F(11)
    max_why_w = (x + BIG_W - 8) - (x + 12) - pf.getlength(why_prefix)
    why_txt = _truncate(card["why"], wf, max_why_w)
    d.text((x + 12, 327), why_prefix, font=pf, fill=INK)
    d.text((x + 12 + pf.getlength(why_prefix), 327), why_txt,
           font=wf, fill=WHY)
    # Source y=342 (left), badge y=341 (right edge 4px from card edge).
    d.text((x + 12, 342), card["source"], font=F(10), fill=FOOT)
    tag_chip(d, x + BIG_W - 4, 341, card["status"])


def draw_big_cards(d):
    for x, card in zip(BIG_X, BIG_CARDS):
        draw_big_card(d, x, card)


# ---------------------------------------------------------------- small cards
SMALL_X = [16, 216, 416, 616, 816]
SMALL_Y = [362, 478, 594]
SMALL_W = 192
SMALL_H = 110

SMALL_CARDS = [
    {
        "region": "NORTH AMERICA", "stamp": "3 DEC",
        "title": "Senate passes Epstein Files Act",
        "body": "Unanimous in the Senate after a 419–4 House vote; now goes "
                "to Trump.",
        "why": "Congress forces full disclosure",
        "source": "Japan Times", "status": "CONFIRMED",
        "scene": scene_court,
    },
    {
        "region": "TECH", "stamp": "3 DEC 10:00 EST",
        "title": "Huang grilled on China chips",
        "body": "Nvidia's chief admits its chips reached China despite "
                "export limits.",
        "why": "Export controls under question",
        "source": "Al Jazeera", "status": "CONFIRMED",
        "scene": scene_chip,
    },
    {
        "region": "MIDDLE EAST", "stamp": "3 DEC",
        "title": "Missile debris hits Riyadh",
        "body": "Debris from an intercepted Houthi missile injures 4 in the "
                "capital.",
        "why": "War spillover reaches the Gulf",
        "source": "Al Jazeera", "status": "CONFIRMED",
        "scene": scene_riyadh,
    },
    {
        "region": "WEST AFRICA", "stamp": "3 DEC",
        "title": "Migrant boat sinks, 224 dead",
        "body": "395 aboard, 171 survived; the toll rose to 224 off "
                "Nouadhibou.",
        "why": "A year's deadliest boat disaster",
        "source": "OneTurn", "status": "REPORTED",
        "scene": scene_boat,
    },
    {
        "region": "MIDDLE EAST", "stamp": "3 DEC",
        "title": "Eisenkot nears ousting Netanyahu",
        "body": "Coalition deals sealed as the former general closes in on "
                "the PM.",
        "why": "Netanyahu faces a challenger",
        "source": "Morning Briefing", "status": "CONFIRMED",
        "scene": scene_knesset,
    },
    {
        "region": "CANADA", "stamp": "3 DEC",
        "title": "AI cyberattack downs export system",
        "body": "Canada takes its export-permit system offline after an "
                "AI-driven attack.",
        "why": "AI hits government systems",
        "source": "Morning Briefing", "status": "CONFIRMED",
        "scene": scene_laptop,
    },
    {
        "region": "TECH", "stamp": "3 DEC",
        "title": "Google launches Gemini 4 Live",
        "body": "Real-time AI promised three times faster than before.",
        "why": "The AI race speeds up again",
        "source": "Morning Briefing", "status": "CONFIRMED",
        "scene": scene_gemini,
    },
    {
        "region": "CULTURE", "stamp": "3 DEC",
        "title": "Bad Bunny tops Spotify Wrapped",
        "body": "Most-streamed artist a record fifth time.",
        "why": "A first: five Wrapped crowns",
        "source": "Morning Briefing", "status": "CONFIRMED",
        "scene": scene_music,
    },
    {
        "region": "SOUTH ASIA", "stamp": "3 DEC",
        "title": "Flood toll nearly doubles to 5,366",
        "body": "Thousands missing declared dead after August's floods.",
        "why": "Toll nearly doubles after recount",
        "source": "UBStandard", "status": "CONFIRMED",
        "scene": scene_flood,
    },
    {
        "region": "MIDDLE EAST", "stamp": "3 DEC",
        "title": "Storm swamps 20,000 shelters",
        "body": "Rain submerges makeshift shelters for displaced families.",
        "why": "20,000 shelters lost in storm",
        "source": "joyofgreen", "status": "CONFIRMED",
        "scene": scene_tent,
    },
    {
        "region": "SPACE", "stamp": "3 DEC 20:14 UTC",
        "title": "Europa Clipper slingshots past Earth",
        "body": "Closest 3,140 km west of Africa; Jupiter orbit due April "
                "2030.",
        "why": "Last free push to Jupiter",
        "source": "NASA / SciTechDaily", "status": "CONFIRMED",
        "scene": scene_clipper,
    },
    {
        "region": "CENTRAL AFRICA", "stamp": "3 DEC",
        "title": "UN warns of famine in three nations",
        "body": "Famine risk flagged across three African countries.",
        "why": "Three nations at famine risk",
        "source": "10things.news", "status": "REPORTED",
        "scene": scene_drought,
    },
    {
        "region": "CENTRAL AFRICA", "stamp": "3 DEC",
        "title": "350+ civilians killed in east",
        "body": "Killings in the eastern regions over the past three months.",
        "why": "Three months of killings",
        "source": "joyofgreen", "status": "REPORTED",
        "scene": scene_houses_alert,
    },
    {
        "region": "LEBANON", "stamp": "1–3 DEC",
        "title": "UN accuses Israel of war crimes",
        "body": "UN rights chief: credible case of war crimes; Türk urges "
                "action.",
        "why": "UN: war crimes case builds",
        "source": "UN OHCHR", "status": "CONFIRMED",
        "scene": scene_un,
    },
]


def tag_chip_mini(d, right_x, y, status):
    """Mini status badge (F(8,True), height 12); `right_x` is the badge's
    right edge. Width is measured from the text, like tag_chip.

    Note: the contract's anchor (x+192-46, y0+3) cannot be a left edge —
    CONFIRMED at F(8,True) measures ~63px wide, so a left edge at x+146
    would run past the card's right edge. Right-edge anchoring (x+192-4,
    same as the big cards) is used instead; agent D to confirm.
    """
    label = status.upper()
    font = F(8, True)
    tw = font.getlength(label)
    bw = int(tw) + 10
    bh = 12
    bx = int(right_x - bw)
    fill = CONFIRMED if status.upper() == "CONFIRMED" else REPORTED
    d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=6, fill=fill)
    d.text((bx + 5, y + 2), label, font=font, fill=(255, 255, 255))
    return bx


def draw_small_card(d, x, y0, card):
    """One small card: 192x110. Scene 192x28, then text rows."""
    d.rectangle([x, y0, x + SMALL_W, y0 + SMALL_H], fill=CARD,
                outline=CARD_EDGE, width=1)
    card["scene"](d, x, y0, SMALL_W, 28)
    # Mini badge, scene top-right.
    tag_chip_mini(d, x + SMALL_W - 4, y0 + 3, card["status"])
    # Eyebrow y0+31, F(8): region colour bold + " · " + stamp.
    eb = F(8, True)
    er = F(8)
    color = REGION_COLORS.get(card["region"].upper(), SUB)
    d.text((x + 8, y0 + 31), card["region"].upper(), font=eb, fill=color)
    x2 = x + 8 + eb.getlength(card["region"].upper())
    d.text((x2, y0 + 31), " · ", font=er, fill=SUB)
    x3 = x2 + er.getlength(" · ")
    stamp_txt = _truncate(card["stamp"], er, (x + SMALL_W - 6) - x3)
    d.text((x3, y0 + 31), stamp_txt, font=er, fill=SUB)
    # Title F(11,True), max 2 lines from y0+43, line height 12.
    title_font = F(11, True)
    title_lines = wrap(card["title"], title_font, SMALL_W - 16)[:2]
    ty = y0 + 43
    for line in title_lines:
        d.text((x + 8, ty), line, font=title_font, fill=INK)
        ty += 12
    # Body F(9), max 2 lines from y0+68, line height 10.
    body_font = F(9)
    body_lines = wrap(card["body"], body_font, SMALL_W - 16)[:2]
    by = y0 + 68
    for line in body_lines:
        d.text((x + 8, by), line, font=body_font, fill=SUB)
        by += 10
    # Why y0+89: bold prefix + purple text, one line, truncated to the
    # card's right edge - 8.
    why_prefix = "Why: "
    pf = F(9, True)
    wf = F(9)
    max_why_w = (x + SMALL_W - 8) - (x + 8) - pf.getlength(why_prefix)
    why_txt = _truncate(card["why"], wf, max_why_w)
    d.text((x + 8, y0 + 89), why_prefix, font=pf, fill=INK)
    d.text((x + 8 + pf.getlength(why_prefix), y0 + 89), why_txt,
           font=wf, fill=WHY)
    # Source F(8) FOOT at the card's bottom, y0+99.
    d.text((x + 8, y0 + 99), card["source"], font=F(8), fill=FOOT)


def draw_small_cards(d):
    """5x3 grid; row 3 has only 4 cards (5th cell empty, known/harmless)."""
    for i, card in enumerate(SMALL_CARDS):
        row, col = divmod(i, 5)
        draw_small_card(d, SMALL_X[col], SMALL_Y[row], card)


# ---------------------------------------------------------------- number strip
NUMBER_STRIP = ("25 killed · 2.05°C · 5,366 · 20,000 shelters · 224 dead · "
                "419–4 · 3,140 km · 5th time")


def draw_number_strip(d):
    """Number strip y 712-736: one centred line, F(13,True) INK."""
    font = F(13, True)
    tw = font.getlength(NUMBER_STRIP)
    d.text(((W - tw) / 2, 716), NUMBER_STRIP, font=font, fill=INK)


# ---------------------------------------------------------------- map
MAP_SEA = (225, 235, 242)    # shallow sea
MAP_LAND = (200, 210, 220)   # rough continent blocks

# Simplified continent blobs (5 rough blocks, no detailed coastlines).
# Design advised by Shihuiapi DeepSeek deepseek-v4.1-flash-1017 (one call);
# coordinates written here by the worker, with one fix: Africa's west
# edge moved in to x~172-176 so dot 14 (West of Africa, 168,874) stays
# in the sea instead of on land.
CONTINENTS = [
    # North America (dots 4, 5, 9, 10, 11).
    [(56, 820), (76, 804), (106, 800), (138, 804), (150, 826),
     (146, 850), (142, 864), (120, 872), (94, 868), (76, 866)],
    # South America (no dots; tapered blob below North America).
    [(120, 876), (144, 880), (154, 900), (146, 922),
     (132, 938), (118, 920), (110, 898), (110, 880)],
    # Europe + Africa, one mass (dots 1, 3, 6, 7, 8, 12, 13, 14*, 15, 16,
    # 17; *dot 14 sits just west of this polygon, in the sea).
    [(192, 764), (226, 760), (252, 772), (252, 812), (246, 850),
     (226, 858), (224, 896), (176, 898), (172, 866), (194, 842)],
    # Asia (dots 2, 12).
    [(258, 812), (280, 804), (306, 808), (326, 826),
     (320, 848), (300, 858), (276, 850), (258, 832)],
    # Australia (no dots; small isolated blob, lower right).
    [(302, 898), (330, 892), (354, 904), (358, 926),
     (340, 942), (310, 936), (296, 918)],
]

# Numbered dots 1-17, pixel coordinates straight from LAYOUT-V5.md.
MAP_DOTS = [
    (228, 809),   # 1 Kyiv
    (314, 825),   # 2 Beijing
    (198, 768),   # 3 Arctic
    (121, 827),   # 4 Washington
    (142, 814),   # 5 Chips hearing
    (245, 850),   # 6 Riyadh
    (181, 858),   # 7 Nouadhibou
    (222, 826),   # 8 Jerusalem
    (108, 812),   # 9 Ottawa
    (76, 829),    # 10 California
    (132, 861),   # 11 Puerto Rico
    (282, 845),   # 12 Nepal
    (222, 848),   # 13 Gaza
    (168, 874),   # 14 West of Africa
    (208, 866),   # 15 Sahel
    (223, 894),   # 16 DR Congo
    (246, 828),   # 17 Beirut
]


def draw_map(d):
    """Map panel x 16-400, y 744-986: white card, sea, 5 land blobs,
    17 numbered dots (deep blue r=7, white F(9,True) number inside).
    No offset bubbles, no leader lines."""
    d.rectangle([16, 744, 400, 986], fill=CARD, outline=CARD_EDGE, width=1)
    d.text((28, 752), "WHERE IT HAPPENED", font=F(11, True), fill=HEADER)
    d.rectangle([24, 768, 392, 978], fill=MAP_SEA)
    for poly in CONTINENTS:
        d.polygon(poly, fill=MAP_LAND)
    num_font = F(9, True)
    for i, (cx, cy) in enumerate(MAP_DOTS, 1):
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=HEADER)
        label = str(i)
        tw = num_font.getlength(label)
        d.text((cx - tw / 2, cy - 5), label, font=num_font,
               fill=(255, 255, 255))


# ---------------------------------------------------------------- ALSO list
ALSO_ITEMS = [
    "US Supreme Court appears divided over state assault-weapons bans",
    "UK to ban schools and hospitals from paying ransomware demands",
    "South Korea top court upholds ex-first lady's 5-year term in "
    "jobs-for-gifts case",
    "China holds combat-readiness patrols in East China Sea as tensions "
    "with Japan rise",
    "Russian petrol output falls 24% as shortages worsen",
    "Iran vows to break US blockade as economic crisis deepens",
    "Papua New Guinea rejects Bougainville independence bid",
    "Pentagon confirms Chinese space-weapons test",
    "US proposes first definition of ultra-processed foods",
    "Gambia votes with marbles, not ballots, in Saturday's presidential "
    "election",
    "Norway's governing party ousts Nobel Peace Prize chair in "
    "unprecedented shake-up",
    "Slovakia evacuates Roma settlement after deadly fire, landslide "
    "threat",
    "Ford to end vehicle production at Cologne plant in June 2028",
    "Germany prepares €6.7B package for offensive space capabilities",
    "Trump opens Syria to accept US military assistance",
]


def draw_also(d):
    """ALSO panel x 408-1008, y 744-986: 15 items, F(11), row height 14,
    first row y = panel top + 28 = 772, each prefixed with '• '.
    Last row y = 772 + 14*14 = 968, glyph bottom ~977 < panel bottom 986."""
    d.rectangle([408, 744, 1008, 986], fill=CARD, outline=CARD_EDGE,
                width=1)
    d.text((420, 752), "ALSO ON THURSDAY 3 DECEMBER", font=F(13, True),
           fill=INK)
    font = F(11)
    y = 772
    for item in ALSO_ITEMS:
        d.text((420, y), "• " + item, font=font, fill=INK)
        y += 14


# ---------------------------------------------------------------- footer
FOOTER_SOURCES = ("Sources: BBC, Al Jazeera, Japan Times, Copernicus/AFP, "
                  "NASA, Morning Briefing, OneTurn, UBStandard, joyofgreen, "
                  "10things.news, SciTechDaily, UN OHCHR")


def draw_footer(d):
    """Footer y 992-1020: sources left (F(10) FOOT, F(9) if too long),
    'Drawn scenes, not photos' right-aligned, F(10,True) INK."""
    font = F(10)
    if font.getlength(FOOTER_SOURCES) > 1008 - 16 - 170:
        font = F(9)
    d.text((16, 1002), FOOTER_SOURCES, font=font, fill=FOOT)
    right = "Drawn scenes, not photos"
    rfont = F(10, True)
    d.text((1008 - rfont.getlength(right), 1002), right, font=rfont,
           fill=INK)


# ---------------------------------------------------------------- main
def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_header(d)
    draw_timeline(d)
    draw_big_cards(d)
    draw_small_cards(d)
    draw_number_strip(d)
    draw_map(d)
    draw_also(d)
    draw_footer(d)
    # Workers B/C insert their calls here (small cards, number strip,
    # map, ALSO list, footer) — only by adding new lines.
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        out = os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")
    else:
        out = "entry.png"
    img.save(out)
    print(out)


if __name__ == "__main__":
    main()
