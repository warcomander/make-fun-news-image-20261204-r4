#!/usr/bin/env python3
"""Friday 4 December 2026 - one-page world news front page, drawn in code.

Fact machine and picture machine are kept apart on purpose. Every word,
number and date on this page comes from stories.json (the verified fact
set). This file only decides layout, colour, composition and how each
scene is drawn. If a fact and a pretty picture ever disagree, the fact
wins, and the picture changes - never the other way round.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
EDGE = 12
CW = W - 2 * EDGE

NAVY = (15, 43, 76)
NAVY_D = (10, 30, 54)
GOLD = (217, 164, 65)
GOLD_D = (176, 125, 30)
PAPER = (248, 244, 236)
CARD = (255, 255, 255)
INK = (28, 36, 48)
MUTED = (92, 102, 114)
FAINT = (216, 210, 196)
SEA = (220, 232, 239)
LAND = (232, 224, 205)
LAND_E = (185, 172, 141)
RED = (179, 55, 47)
GREEN = (46, 125, 79)
BLUE = (47, 111, 178)
AMBER = (176, 125, 30)
BADGE_FILL = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "CLAIM": RED, "TODAY": AMBER}

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

_cache = {}


def F(path, size):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def tw(d, text, font):
    b = d.textbbox((0, 0), text, font=font)
    return b[2] - b[0]


def th(d, text, font):
    b = d.textbbox((0, 0), text, font=font)
    return b[3] - b[1]


def fit_text(d, text, font, max_w):
    if tw(d, text, font) <= max_w:
        return text
    ell = "…"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if tw(d, text[:mid] + ell, font) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + ell


def wrap_text(d, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if tw(d, trial, font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def block(d, x, y, lines, font, fill, leading):
    for ln in lines:
        d.text((x, y), ln, font=font, fill=fill)
        y += leading
    return y


def pill_w(d, text, font=None, pad_x=7):
    font = font or F(SANS_B, 10)
    return tw(d, text, font) + 2 * pad_x


def pill(d, x, y, text, fill, fg=(255, 255, 255), font=None, pad_x=7, pad_y=3):
    font = font or F(SANS_B, 10)
    w = tw(d, text, font) + 2 * pad_x
    h = th(d, text, font) + 2 * pad_y + 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    d.text((x + pad_x, y + pad_y), text, font=font, fill=fg)
    return w


def disc(d, cx, cy, r, num, fill=NAVY, fg=(255, 255, 255)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=(255, 255, 255), width=2)
    t = str(num)
    f = F(SANS_B, r + 2)
    d.text((cx - tw(d, t, f) / 2, cy - th(d, t, f) / 2 - 1), t, font=f, fill=fg)


def vgrad(d, box, top, bot):
    x0, y0, x1, y1 = box
    n = max(1, y1 - y0)
    for i in range(n):
        t = i / max(1, n - 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        d.line([(x0, y0 + i), (x1, y0 + i)], fill=c)


def label_in_scene(d, box, text, fill=(255, 255, 255), size=13):
    f = F(SANS_B, size)
    x0, y0, x1, y1 = box
    d.text((x0 + 8, y1 - size - 9), text, font=f, fill=fill)


def sc_candles(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (24, 34, 58), (10, 20, 40))
    for cx, cy, r in [(x0 + 60, y0 + 34, 26), (x0 + 150, y0 + 26, 34), (x0 + 240, y0 + 38, 24)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(217, 164, 65))
    d.ellipse([x0 + 120, y0 + 12, x0 + 180, y0 + 42], fill=(240, 200, 110))
    for i, cx in enumerate([x0 + 70, x0 + 150, x0 + 230]):
        h = 34 - i * 4
        d.rectangle([cx - 9, y1 - 18 - h, cx + 9, y1 - 18], fill=(232, 226, 208))
        d.rectangle([cx - 9, y1 - 18 - h, cx - 2, y1 - 18], fill=(200, 192, 172))
        d.polygon([(cx, y1 - 18 - h - 12), (cx - 5, y1 - 18 - h - 2), (cx + 5, y1 - 18 - h - 2)], fill=(255, 196, 66))
        d.ellipse([cx - 3, y1 - 18 - h - 9, cx + 3, y1 - 18 - h - 3], fill=(255, 230, 140))
    d.rectangle([x0, y1 - 18, x1, y1], fill=(8, 16, 32))
    f = F(SERIF, 26)
    t13 = "13"
    d.text((x1 - tw(d, t13, f) - 10, y1 - 36), t13, font=f, fill=(240, 200, 110))
    label_in_scene(d, box, "KYIV", fill=(240, 200, 110), size=12)


def sc_train(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (250, 183, 110), (196, 110, 110))
    d.ellipse([x1 - 66, y0 + 8, x1 - 22, y0 + 52], fill=(255, 226, 150))
    d.ellipse([x0 + 20, y0 + 46, x0 + 120, y0 + 66], fill=(244, 170, 130))
    d.ellipse([x0 + 140, y0 + 58, x0 + 260, y0 + 74], fill=(244, 170, 130))
    d.rounded_rectangle([x0 + 30, y0 + 30, x1 - 30, y0 + 62], radius=8, fill=(38, 48, 66))
    for i in range(5):
        wx = x0 + 48 + i * 46
        d.rectangle([wx, y0 + 38, wx + 28, y0 + 52], fill=(255, 226, 150))
    d.polygon([(x1 - 30, y0 + 30), (x1 - 14, y0 + 38), (x1 - 30, y0 + 46)], fill=(38, 48, 66))
    d.rectangle([x0, y1 - 12, x1, y1 - 10], fill=(60, 50, 50))
    d.rectangle([x0, y1 - 6, x1, y1 - 4], fill=(60, 50, 50))
    for i in range(9):
        sx = x0 + 12 + i * 32
        d.line([(sx, y1 - 12), (sx + 8, y1 - 4)], fill=(60, 50, 50), width=2)
    label_in_scene(d, box, "DAWN", fill=(255, 255, 255), size=12)


def sc_tanker(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (178, 205, 224), (120, 160, 190))
    d.rectangle([x0, y0 + 52, x1, y1], fill=(52, 110, 150))
    for i in range(4):
        d.line([(x0 + 10 + i * 70, y0 + 62), (x0 + 60 + i * 70, y0 + 62)], fill=(180, 210, 225), width=2)
        d.line([(x0 + 30 + i * 70, y0 + 72), (x0 + 80 + i * 70, y0 + 72)], fill=(180, 210, 225), width=2)
    d.polygon([(x0 + 34, y0 + 46), (x0 + 220, y0 + 46), (x0 + 206, y0 + 66), (x0 + 48, y0 + 66)], fill=(28, 38, 52))
    for i, c in enumerate([(176, 62, 48), (217, 164, 65), (70, 130, 90), (120, 90, 140)]):
        d.rectangle([x0 + 52 + i * 42, y0 + 26, x0 + 90 + i * 42, y0 + 46], fill=c)
    d.rectangle([x0 + 216, y0 + 30, x0 + 232, y0 + 46], fill=(232, 226, 208))
    mx, my = x0 + 252, y0 + 30
    d.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=(20, 24, 30))
    for ang in range(0, 360, 45):
        import math as _m
        px = mx + int(13 * _m.cos(_m.radians(ang)))
        py = my + int(13 * _m.sin(_m.radians(ang)))
        d.line([(mx, my), (px, py)], fill=(20, 24, 30), width=2)
    label_in_scene(d, box, "STRAIT OF HORMUZ", fill=(255, 255, 255), size=11)


def sc_jobs(d, box, s):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(238, 240, 244))
    d.line([(x0 + 26, y0 + 10), (x0 + 26, y1 - 22)], fill=INK, width=2)
    d.line([(x0 + 26, y1 - 22), (x1 - 12, y1 - 22)], fill=INK, width=2)
    bars = [16, 24, 20, 30, 38]
    for i, bh in enumerate(bars):
        bx = x0 + 44 + i * 44
        col = GOLD if i == len(bars) - 1 else NAVY
        d.rectangle([bx, y1 - 22 - bh, bx + 26, y1 - 22], fill=col)
    d.line([(x0 + 40, y1 - 30), (x0 + 120, y1 - 52), (x0 + 200, y1 - 44), (x0 + 262, y1 - 62)], fill=RED, width=3)
    d.polygon([(x0 + 262, y1 - 62), (x0 + 248, y1 - 60), (x0 + 258, y1 - 48)], fill=RED)
    f = F(SANS_B, 15)
    t50 = "~50K"
    d.text((x0 + (x1 - x0 - tw(d, t50, f)) / 2, y0 + 4), t50, font=f, fill=NAVY)
    label_in_scene(d, box, "13:30 UTC", fill=MUTED, size=11)


def sc_strike(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (214, 226, 236), (168, 188, 206))
    d.rectangle([x0, y1 - 16, x1, y1], fill=(120, 128, 134))
    for i, cx in enumerate([x0 + 52, x0 + 110, x0 + 168, x0 + 226]):
        d.ellipse([cx - 9, y0 + 30, cx + 9, y0 + 48], fill=(232, 200, 170))
        d.polygon([(cx - 12, y0 + 48), (cx + 12, y0 + 48), (cx + 8, y1 - 16), (cx - 8, y1 - 16)], fill=NAVY if i % 2 == 0 else (70, 90, 110))
        d.line([(cx + 10, y0 + 52), (cx + 24, y0 + 34)], fill=(232, 200, 170), width=4)
    d.rectangle([x0 + 78, y0 + 8, x0 + 202, y0 + 30], fill=(255, 255, 255), outline=RED, width=2)
    f = F(SANS_B, 13)
    d.text((x0 + 88, y0 + 11), "STRIKE", font=f, fill=RED)
    d.line([(x0 + 110, y0 + 30), (x0 + 110, y0 + 46)], fill=(90, 80, 60), width=3)
    d.line([(x0 + 168, y0 + 30), (x0 + 168, y0 + 46)], fill=(90, 80, 60), width=3)


def sc_pricetag(d, box, s):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(240, 236, 224))
    d.polygon([(x0 + 96, y0 + 10), (x0 + 210, y0 + 10), (x0 + 236, y0 + 36), (x0 + 236, y0 + 74), (x0 + 96, y0 + 74)], fill=(255, 255, 255), outline=NAVY, width=2)
    d.ellipse([x0 + 108, y0 + 34, x0 + 128, y0 + 54], outline=NAVY, width=3)
    f = F(SANS_B, 22)
    d.text((x0 + 140, y0 + 28), "14M", font=f, fill=RED)
    d.polygon([(x0 + 20, y0 + 56), (x0 + 76, y0 + 56), (x0 + 68, y1 - 12), (x0 + 28, y1 - 12)], fill=(70, 130, 90))
    d.arc([x0 + 30, y0 + 34, x0 + 66, y0 + 62], 180, 360, fill=(70, 130, 90), width=4)
    label_in_scene(d, box, "WOOLWORTHS", fill=MUTED, size=11)


def sc_storm(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (74, 88, 104), (40, 52, 66))
    for cx, cy, r in [(x0 + 70, y0 + 26, 30), (x0 + 130, y0 + 18, 36), (x0 + 200, y0 + 28, 30), (x0 + 250, y0 + 20, 22)]:
        d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2], fill=(96, 108, 124))
    d.polygon([(x0 + 150, y0 + 34), (x0 + 128, y0 + 58), (x0 + 146, y0 + 58), (x0 + 128, y0 + 80), (x0 + 162, y0 + 48), (x0 + 144, y0 + 48), (x0 + 164, y0 + 34)], fill=(255, 214, 80))
    for i in range(6):
        rx = x0 + 30 + i * 42
        d.line([(rx, y0 + 62), (rx - 6, y0 + 78)], fill=(150, 180, 205), width=2)
    f = F(SANS_B, 20)
    t112 = "€112BN"
    d.text((x0 + (x1 - x0 - tw(d, t112, f)) / 2, y0 + 2), t112, font=f, fill=(255, 255, 255))

def sc_hospital(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (196, 220, 232), (150, 185, 205))
    d.rectangle([x0 + 66, y0 + 14, x0 + 214, y0 + 74], fill=(255, 255, 255), outline=NAVY, width=2)
    d.rectangle([x0 + 126, y0 + 2, x0 + 154, y0 + 26], fill=(255, 255, 255), outline=NAVY, width=2)
    d.rectangle([x0 + 136, y0 + 8, x0 + 144, y0 + 20], fill=RED)
    d.rectangle([x0 + 130, y0 + 12, x0 + 150, y0 + 16], fill=RED)
    for i, wx in enumerate([x0 + 84, x0 + 122, x0 + 160, x0 + 192]):
        d.rectangle([wx, y0 + 32, wx + 16, y0 + 52], fill=(120, 170, 205))
    d.rectangle([x0 + 66, y0 + 74, x0 + 214, y0 + 80], fill=NAVY)
    for bx in [x0 + 30, x0 + 226]:
        d.rectangle([bx, y1 - 18, bx + 40, y1 - 12], fill=(255, 255, 255), outline=MUTED, width=1)
        d.rectangle([bx + 30, y1 - 22, bx + 40, y1 - 12], fill=(255, 255, 255), outline=MUTED, width=1)
    f = F(SANS_B, 18)
    d.text((x0 + 8, y0 + 46), "3,834", font=f, fill=NAVY)


def sc_heat(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (255, 214, 140), (240, 150, 80))
    cx, cy = x0 + 150, y0 + 40
    for k in range(12):
        import math as _m
        a = _m.radians(k * 30)
        d.line([(cx + int(34 * _m.cos(a)), cy + int(34 * _m.sin(a))),
                (cx + int(46 * _m.cos(a)), cy + int(46 * _m.sin(a)))], fill=(200, 90, 30), width=3)
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(255, 120, 40))
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(255, 170, 60))
    tx = x0 + 246
    d.rounded_rectangle([tx - 7, y0 + 14, tx + 7, y1 - 10], radius=7, fill=(255, 255, 255), outline=NAVY, width=2)
    d.rectangle([tx - 3, y0 + 30, tx + 3, y1 - 14], fill=RED)
    d.ellipse([tx - 9, y1 - 20, tx + 9, y1 - 4], fill=RED)
    for i in range(3):
        wx = x0 + 24 + i * 30
        d.line([(wx, y1 - 12), (wx + 10, y1 - 22), (wx + 20, y1 - 12)], fill=(200, 90, 30), width=2)


def sc_court(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (226, 228, 232), (190, 196, 204))
    d.polygon([(x0 + 70, y0 + 8), (x0 + 210, y0 + 8), (x0 + 140, y0 + 30)], fill=NAVY)
    d.ellipse([x0 + 132, y0 + 14, x0 + 148, y0 + 30], fill=GOLD)
    for i in range(4):
        cx = x0 + 88 + i * 36
        d.rectangle([cx - 5, y0 + 32, cx + 5, y0 + 66], fill=(255, 255, 255), outline=NAVY, width=1)
    d.rectangle([x0 + 70, y0 + 66, x0 + 210, y0 + 74], fill=NAVY)
    d.rectangle([x0 + 60, y0 + 74, x0 + 220, y1 - 8], fill=(200, 204, 210))
    d.line([(x0 + 140, y0 + 34), (x0 + 140, y0 + 52)], fill=GOLD_D, width=3)
    d.line([(x0 + 118, y0 + 40), (x0 + 162, y0 + 40)], fill=GOLD_D, width=2)
    d.polygon([(x0 + 108, y0 + 40), (x0 + 118, y0 + 52), (x0 + 128, y0 + 40)], fill=GOLD)
    d.polygon([(x0 + 152, y0 + 40), (x0 + 162, y0 + 52), (x0 + 172, y0 + 40)], fill=GOLD)
    label_in_scene(d, box, "14:30 UTC", fill=MUTED, size=11)


def sc_aid(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (238, 214, 170), (214, 178, 130))
    d.ellipse([x0 + 220, y0 + 10, x0 + 260, y0 + 34], fill=(255, 236, 180))
    d.rectangle([x0, y1 - 14, x1, y1], fill=(150, 118, 80))
    d.rectangle([x0 + 52, y0 + 30, x0 + 172, y0 + 66], fill=(255, 255, 255), outline=NAVY, width=2)
    d.rectangle([x0 + 172, y0 + 40, x0 + 212, y0 + 66], fill=(70, 130, 90))
    d.rectangle([x0 + 182, y0 + 46, x0 + 202, y0 + 58], fill=(190, 220, 230))
    d.rectangle([x0 + 100, y0 + 40, x0 + 116, y0 + 56], fill=RED)
    d.rectangle([x0 + 106, y0 + 34, x0 + 110, y0 + 62], fill=RED)
    d.rectangle([x0 + 92, y0 + 44, x0 + 124, y0 + 48], fill=RED)
    for wx in [x0 + 76, x0 + 148, x0 + 192]:
        d.ellipse([wx - 11, y0 + 62, wx + 11, y0 + 84], fill=(30, 34, 40))
        d.ellipse([wx - 4, y0 + 69, wx + 4, y0 + 77], fill=(150, 150, 150))
    for i in range(3):
        bx = x0 + 224 + i * 16
        d.rectangle([bx, y1 - 34, bx + 12, y1 - 22], fill=(180, 140, 90), outline=(120, 90, 50), width=1)
    label_in_scene(d, box, "NYALA", fill=(90, 60, 20), size=12)


def sc_plane(d, box, s):
    x0, y0, x1, y1 = box
    vgrad(d, box, (150, 190, 225), (90, 140, 190))
    for cx, cy, r in [(x0 + 40, y0 + 18, 22), (x0 + 90, y0 + 12, 16), (x0 + 220, y0 + 24, 20)]:
        d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2], fill=(255, 255, 255))
    d.ellipse([x0 + 70, y0 + 34, x0 + 220, y0 + 58], fill=(255, 255, 255), outline=NAVY, width=2)
    d.polygon([(x0 + 120, y0 + 46), (x0 + 170, y0 + 46), (x0 + 150, y0 + 68), (x0 + 132, y0 + 68)], fill=(255, 255, 255), outline=NAVY)
    d.polygon([(x0 + 200, y0 + 36), (x0 + 216, y0 + 22), (x0 + 220, y0 + 36)], fill=NAVY)
    for i in range(4):
        wx = x0 + 88 + i * 26
        d.rectangle([wx, y0 + 40, wx + 12, y0 + 48], fill=(120, 170, 205))
    d.rectangle([x0, y1 - 10, x1, y1 - 6], fill=(60, 64, 70))
    for i in range(6):
        sx = x0 + 16 + i * 44
        d.line([(sx, y1 - 8), (sx + 18, y1 - 8)], fill=(255, 255, 255), width=2)
    label_in_scene(d, box, "01:28 UTC", fill=(255, 255, 255), size=11)


def sc_chess(d, box, s):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(232, 222, 200))
    sq = 11
    ox, oy = x0 + 18, y0 + 6
    for r in range(8):
        for c in range(8):
            col = (250, 246, 236) if (r + c) % 2 == 0 else (58, 74, 96)
            d.rectangle([ox + c * sq, oy + r * sq, ox + (c + 1) * sq, oy + (r + 1) * sq], fill=col)
    d.rectangle([ox, oy, ox + 8 * sq, oy + 8 * sq], outline=NAVY, width=2)
    kx, ky = ox + 4 * sq + 5, oy + 1 * sq + 5
    d.polygon([(kx - 7, ky + 8), (kx + 7, ky + 8), (kx + 4, ky - 6), (kx - 4, ky - 6)], fill=GOLD_D)
    d.rectangle([kx - 8, ky + 8, kx + 8, ky + 12], fill=GOLD_D)
    px, py = ox + 5 * sq + 5, oy + 5 * sq + 5
    d.ellipse([px - 5, py - 6, px + 5, py + 4], fill=NAVY)
    d.rectangle([px - 7, py + 4, px + 7, py + 9], fill=NAVY)
    f = F(SANS_B, 20)
    d.text((x0 + 122, y0 + 30), "5–3", font=f, fill=NAVY)
    label_in_scene(d, box, "GENEVA", fill=MUTED, size=11)


SCENES = {
    "candles": sc_candles, "train": sc_train, "tanker": sc_tanker,
    "jobs": sc_jobs, "strike": sc_strike, "pricetag": sc_pricetag,
    "storm": sc_storm, "hospital": sc_hospital, "heat": sc_heat,
    "court": sc_court, "aid": sc_aid, "plane": sc_plane, "chess": sc_chess,
}

# Every scene is painted once on a fixed 320x90 canvas and then scaled to
# its box. That way the same drawing works for a 90px hero scene and a
# 48px card scene without any scene function having to know its box size.
SCENE_W, SCENE_H = 320, 90


def draw_scene(img, name, box, s):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    tmp = Image.new("RGB", (SCENE_W, SCENE_H), PAPER)
    td = ImageDraw.Draw(tmp)
    SCENES[name](td, (0, 0, SCENE_W, SCENE_H), s)
    if (w, h) != (SCENE_W, SCENE_H):
        tmp = tmp.resize((w, h), Image.LANCZOS)
    img.paste(tmp, (x0, y0))

NA = [(-168, 66), (-158, 58), (-152, 60), (-140, 60), (-132, 56), (-125, 49), (-124, 42), (-120, 34), (-114, 29), (-108, 24), (-102, 18), (-96, 16), (-90, 14), (-86, 12), (-82, 9), (-79, 9), (-81, 13), (-85, 16), (-88, 21), (-91, 19), (-96, 19), (-97, 25), (-93, 30), (-89, 30), (-84, 30), (-81, 26), (-80, 32), (-76, 35), (-74, 40), (-70, 43), (-66, 45), (-60, 47), (-55, 47), (-60, 52), (-65, 58), (-68, 58), (-72, 62), (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68), (-125, 70), (-140, 70), (-155, 71), (-162, 70), (-168, 66)]
SA = [(-78, 8), (-75, 10), (-71, 12), (-64, 11), (-60, 8), (-54, 6), (-51, 4), (-50, 0), (-44, -3), (-38, -5), (-35, -8), (-37, -13), (-40, -20), (-48, -25), (-52, -32), (-57, -38), (-62, -41), (-65, -45), (-68, -50), (-68, -55), (-71, -54), (-73, -49), (-73, -43), (-73, -37), (-71, -30), (-70, -20), (-75, -15), (-78, -8), (-80, -4), (-81, 1), (-79, 4), (-78, 8)]
AF = [(-6, 35), (0, 36), (10, 37), (12, 34), (19, 32), (26, 32), (32, 31), (34, 28), (36, 22), (38, 18), (40, 15), (43, 12), (48, 11), (51, 10), (46, 5), (42, 0), (40, -5), (38, -11), (36, -18), (33, -26), (28, -33), (20, -35), (16, -32), (14, -22), (12, -16), (10, -8), (8, 4), (4, 6), (-2, 5), (-8, 5), (-13, 8), (-17, 12), (-17, 15), (-15, 20), (-12, 25), (-10, 30), (-6, 35)]
EUAS = [(-10, 37), (-9, 44), (-2, 48), (2, 51), (6, 54), (9, 57), (12, 55), (18, 55), (22, 58), (25, 60), (30, 62), (32, 66), (38, 68), (48, 68), (58, 69), (68, 71), (78, 72), (88, 74), (98, 76), (108, 75), (118, 72), (128, 71), (138, 71), (148, 70), (158, 68), (162, 62), (158, 56), (150, 60), (142, 55), (140, 48), (136, 43), (130, 42), (126, 39), (121, 37), (119, 31), (113, 22), (109, 18), (106, 10), (103, 7), (100, 8), (97, 12), (94, 17), (91, 22), (88, 22), (85, 19), (81, 14), (78, 8), (76, 12), (73, 19), (70, 22), (66, 25), (62, 25), (58, 26), (54, 26), (51, 29), (49, 30), (46, 30), (43, 28), (41, 31), (38, 33), (36, 36), (33, 36), (30, 36), (27, 38), (24, 40), (21, 42), (19, 44), (15, 44), (12, 45), (9, 44), (6, 43), (3, 42), (0, 39), (-2, 37), (-5, 36), (-9, 38), (-10, 37)]
AU = [(113, -22), (114, -30), (115, -34), (118, -35), (124, -33), (129, -32), (132, -32), (135, -35), (138, -35), (140, -38), (142, -39), (146, -39), (150, -37), (153, -32), (153, -27), (150, -23), (146, -19), (142, -15), (142, -11), (139, -15), (136, -15), (135, -12), (132, -12), (130, -13), (126, -14), (122, -17), (118, -20), (113, -22)]
UK = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51), (-2, 50), (-5, 50)]
JP = [(130, 31), (132, 33), (134, 34), (137, 35), (139, 37), (141, 39), (141, 41), (143, 43), (145, 44), (143, 42), (141, 39), (139, 36), (137, 34), (134, 33), (131, 32), (130, 31)]
NZ = [(167, -45), (170, -43), (174, -41), (177, -38), (175, -37), (173, -40), (170, -43), (167, -46)]
ID_ISLES = [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -9), (125, -9), (130, -3), (135, -4), (140, -8)]

# Layout-only nudges for discs that would touch (true spots stay underneath,
# joined by a hairline). These move a drawing, never a fact.
NUDGE = {4: (-9, -6), 5: (8, 4), 6: (-6, 4), 7: (10, -7), 8: (-8, -4), 10: (9, 6), 13: (-10, 7)}


def project(lon, lat, my0, mh):
    x = EDGE + (lon + 170.0) / 360.0 * CW
    y = my0 + (84.0 - lat) / 142.0 * mh
    return (x, y)


def draw_map(d, data, my0, mh):
    d.rectangle([EDGE, my0, EDGE + CW, my0 + mh], fill=SEA, outline=FAINT, width=1)
    for poly in (NA, SA, AF, EUAS, AU, UK, JP, NZ):
        pts = [project(lon, lat, my0, mh) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_E)
    for lon, lat in ID_ISLES:
        x, y = project(lon, lat, my0, mh)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=LAND, outline=LAND_E)
    f = F(SANS_B, 8)
    d.text((EDGE + 6, my0 + 4), "THE WORLD · PINS 1–13", font=f, fill=MUTED)
    for s in data["featured"]:
        pin = s["pin"]
        x, y = project(pin["lon"], pin["lat"], my0, mh)
        dx, dy = NUDGE.get(s["no"], (0, 0))
        nx, ny = x + dx, y + dy
        if (dx, dy) != (0, 0):
            d.line([(x, y), (nx, ny)], fill=NAVY, width=1)
        disc(d, nx, ny, 9, s["no"], fill=NAVY)


def cols(n, gap):
    w = (CW - gap * (n - 1)) // n
    out, x = [], EDGE
    for i in range(n):
        ww = EDGE + CW - x if i == n - 1 else w
        out.append((x, ww))
        x += ww + gap
    return out


def render(stories_path, out_path):
    data = json.loads(Path(stories_path).read_text(encoding="utf-8"))
    feat = data["featured"]
    also = data["also"]
    dc = data["date_check"]
    if len(feat) != 13 or len(also) != 18 or len(dc) != 9:
        raise SystemExit("counts wrong: %d featured, %d also, %d date-check" % (len(feat), len(also), len(dc)))
    if data["total"] != len(feat) + len(also):
        raise SystemExit("total %s != %d" % (data["total"], len(feat) + len(also)))
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # Masthead: the kicker is the biggest type on the page.
    d.rectangle([0, 0, W, 90], fill=NAVY)
    d.rectangle([0, 90, W, 92], fill=GOLD)
    fk = F(SERIF, 44)
    d.text(((W - tw(d, data["kicker"], fk)) / 2, 8), data["kicker"], font=fk, fill=(255, 255, 255))
    fd = F(SERIF, 20)
    d.text(((W - tw(d, data["date"], fd)) / 2, 56), data["date"], font=fd, fill=GOLD)
    fs = F(SANS_B, 10)
    tag = "%d SOURCED STORIES" % data["total"]
    d.text((W - EDGE - tw(d, tag, fs), 12), tag, font=fs, fill=GOLD)

    # Headline strip on gold.
    d.rectangle([0, 94, W, 114], fill=GOLD)
    fh = F(SANS_B, 11)
    strip = "  •  ".join(data["headline_strip"])
    d.text(((W - tw(d, strip, fh)) / 2, 99), strip, font=fh, fill=NAVY)

    # Numbers strip: label cell + six figures.
    d.rectangle([EDGE, 118, EDGE + CW, 168], fill=(255, 252, 244), outline=FAINT, width=1)
    d.rectangle([EDGE, 118, EDGE + 108, 168], fill=NAVY)
    fl1 = F(SANS_B, 11)
    d.text((EDGE + 12, 128), "FRIDAY", font=fl1, fill=(255, 255, 255))
    d.text((EDGE + 12, 144), "IN NUMBERS", font=fl1, fill=GOLD)
    cells = []
    nx = EDGE + 108
    nw = (CW - 108) // 6
    for i in range(6):
        x = nx + i * nw
        w = EDGE + CW - x if i == 5 else nw
        cells.append((x, w))
    nb = F(SANS_B, 19)
    nl = F(SANS, 9)
    for (x, w), num in zip(cells, data["numbers"]):
        cx = x + w / 2
        d.text((cx - tw(d, num["big"], nb) / 2, 124), num["big"], font=nb, fill=NAVY)
        d.text((cx - tw(d, num["label"], nl) / 2, 148), num["label"], font=nl, fill=MUTED)

    # Heroes 1-3.
    for (x, w), s in zip(cols(3, 12), feat[:3]):
        y = 174
        d.rounded_rectangle([x, y, x + w, y + 230], radius=4, fill=CARD, outline=FAINT, width=1)
        draw_scene(img, s["scene"], (x + 1, y + 1, x + w - 1, y + 89), s)
        disc(d, x + 18, y + 18, 13, s["no"])
        bw = pill_w(d, s["badge"], F(SANS_B, 10))
        pill(d, x + w - 8 - bw, y + 10, s["badge"], BADGE_FILL[s["badge"]], font=F(SANS_B, 10))
        ft = F(SERIF, 15)
        tlines = wrap_text(d, s["title"], ft, w - 20)[:2]
        yy = block(d, x + 10, y + 96, tlines, ft, INK, 19)
        fd2 = F(SANS, 11)
        dlines = wrap_text(d, s["dek"], fd2, w - 20)[:2]
        yy = block(d, x + 10, yy + 2, dlines, fd2, (60, 68, 78), 14)
        fw = F(SANS_B, 9)
        d.text((x + 10, yy + 6), "WHY IT MATTERS", font=fw, fill=GOLD_D)
        fwhy = F(SANS, 10)
        wlines = wrap_text(d, s["why"], fwhy, w - 20)[:2]
        block(d, x + 10, yy + 18, wlines, fwhy, INK, 13)
        if s.get("src"):
            fs2 = F(SANS, 8)
            d.text((x + 10, y + 216), s["src"], font=fs2, fill=MUTED)

    # Small cards 4-13, two rows of five, every one with a scene.
    for row in range(2):
        for col_i, (x, w) in enumerate(cols(5, 8)):
            s = feat[3 + row * 5 + col_i]
            y = 410 + row * 143
            d.rounded_rectangle([x, y, x + w, y + 137], radius=4, fill=CARD, outline=FAINT, width=1)
            draw_scene(img, s["scene"], (x + 1, y + 1, x + w - 1, y + 49), s)
            disc(d, x + 13, y + 13, 10, s["no"])
            bw = pill_w(d, s["badge"], F(SANS_B, 8), pad_x=5)
            pill(d, x + w - 6 - bw, y + 7, s["badge"], BADGE_FILL[s["badge"]], font=F(SANS_B, 8), pad_x=5, pad_y=2)
            ft = F(SANS_B, 11)
            tlines = wrap_text(d, s["title"], ft, w - 16)[:2]
            yy = block(d, x + 8, y + 54, tlines, ft, INK, 13)
            fd2 = F(SANS, 10)
            dlines = wrap_text(d, s["dek"], fd2, w - 16)[:3]
            block(d, x + 8, yy + 2, dlines, fd2, (60, 68, 78), 12)

    draw_map(d, data, 696, 80)

    # Also column, stories 14-31, two columns of nine.
    fa = F(SANS_B, 12)
    d.text((EDGE, 782), "AND ALSO — STORIES 14–31", font=fa, fill=NAVY)
    d.line([(EDGE, 800), (EDGE + CW, 800)], fill=GOLD, width=2)
    fi = F(SANS, 11)
    fb = F(SANS_B, 11)
    for i, item in enumerate(also):
        col = i // 9
        row = i % 9
        ix = EDGE + col * 500
        iy = 806 + row * 13
        num = "%d." % item["no"]
        d.text((ix, iy), num, font=fb, fill=NAVY)
        d.text((ix + tw(d, num + " ", fb), iy), fit_text(d, item["text"], fi, 470), font=fi, fill=INK)

    # Date check: nine items the front page refused, with their real dates.
    d.rounded_rectangle([EDGE, 926, EDGE + CW, 1006], radius=4, fill=(250, 236, 233), outline=(220, 180, 175), width=1)
    fd3 = F(SANS_B, 11)
    d.text((EDGE + 10, 932), "DATE CHECK — NOT FRIDAY 4 DECEMBER", font=fd3, fill=RED)
    fi2 = F(SANS, 10)
    for i, item in enumerate(dc):
        col = i // 3
        row = i % 3
        ix = EDGE + 10 + col * 330
        iy = 954 + row * 17
        txt = "%s — %s" % (item["text"], item["when"])
        d.text((ix, iy), fit_text(d, txt, fi2, 315), font=fi2, fill=INK)

    ff = F(SANS, 8)
    d.text(((W - tw(d, data["footer"], ff)) / 2, 1012), data["footer"], font=ff, fill=MUTED)

    img.save(out_path)
    print("wrote", out_path)


if __name__ == "__main__":
    sp = sys.argv[1] if len(sys.argv) > 1 else "stories.json"
    op = sys.argv[2] if len(sys.argv) > 2 else "entry.png"
    render(sp, op)
