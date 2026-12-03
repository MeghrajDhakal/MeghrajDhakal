#!/usr/bin/env python3
"""
16-Bit Pixel Studio SVG Asset Generator for MeghrajDhakal's GitHub Profile README.

Generates razor-sharp, crisp-edge pixel-art SVGs with true 5x7 bitmap pixel
typography (zero external font dependencies), compact SVG path encoding,
and subtle CSS animations.

Usage:
    python3 scripts/generate_assets.py                    # Generate all SVGs
    python3 scripts/generate_assets.py --update-telemetry # Fetch live GitHub stats & refresh telemetry-card.svg
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
HEADERS_DIR = ASSETS / "headers"

# ---------------------------------------------------------------------------
# Hand-Engineered 5x7 Bitmap Pixel Font (Upper + Digits + Punctuation)
# Every glyph is 7 rows x 5 cols ('#' = lit pixel, '.' = empty)
# ---------------------------------------------------------------------------
FONT_5X7: Dict[str, List[str]] = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", "..##.", "..##."],
    ",": [".....", ".....", ".....", ".....", "..##.", "..#..", ".#..."],
    ":": [".....", "..##.", "..##.", ".....", "..##.", "..##.", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "&": [".##..", "#..#.", ".##..", ".#.#.", "#..#.", "#..#.", ".##.#"],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "@": [".###.", "#...#", "#.##.", "#.#.#", "#.###", "#....", ".###."],
    "#": [".#.#.", "#####", ".#.#.", ".#.#.", "#####", ".#.#.", "....."],
    "%": ["##..#", "##.#.", "..#..", "..#..", ".#.##", "#..##", "....."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "(": ["..#..", ".#...", "#....", "#....", "#....", ".#...", "..#.."],
    ")": ["..#..", "...#.", "....#", "....#", "....#", "...#.", "..#.."],
    "|": ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "•": [".....", ".....", "..#..", ".###.", "..#..", ".....", "....."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
}


def text_width(text: str, px: int, tracking: int = 1) -> int:
    if not text:
        return 0
    return (len(text) * (5 + tracking) - tracking) * px


def _rects_to_path(rects: List[Tuple[int, int, int, int]], fill: str) -> str:
    """Pack rectangles of a single color into one compact SVG <path>."""
    if not rects:
        return ""
    cmds = [f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in rects]
    return f'<path fill="{fill}" d="{"".join(cmds)}"/>'


def draw_bitmap_text(
    text: str,
    x: int,
    y: int,
    px: int,
    fill: str,
    shadow: Optional[str] = None,
    shadow_dx: int = 1,
    shadow_dy: int = 1,
    top_tint: Optional[str] = None,
    tracking: int = 1,
) -> str:
    """Render crisp bitmap pixel text packed into minimal SVG <path> elements."""
    s = text.upper()
    parts: List[str] = []

    def _collect(ox: int, oy: int, row_filter=None) -> List[Tuple[int, int, int, int]]:
        rects: List[Tuple[int, int, int, int]] = []
        cursor_x = ox
        for ch in s:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for r_idx, row in enumerate(glyph):
                if row_filter and not row_filter(r_idx):
                    continue
                c = 0
                while c < len(row):
                    if row[c] == "#":
                        start = c
                        while c < len(row) and row[c] == "#":
                            c += 1
                        rects.append((cursor_x + start * px, oy + r_idx * px, (c - start) * px, px))
                    else:
                        c += 1
            cursor_x += (5 + tracking) * px
        return rects

    if shadow:
        parts.append(_rects_to_path(_collect(x + shadow_dx * px, y + shadow_dy * px), shadow))
    if top_tint:
        parts.append(_rects_to_path(_collect(x, y, lambda r: r < 3), top_tint))
        parts.append(_rects_to_path(_collect(x, y, lambda r: r >= 3), fill))
    else:
        parts.append(_rects_to_path(_collect(x, y), fill))
    return "\n".join(p for p in parts if p)


def draw_sprite(
    grid: List[str],
    x: int,
    y: int,
    px: int,
    palette: Dict[str, str],
    group_attrs: str = "",
) -> str:
    """Render an ASCII pixel-art sprite grid as per-color merged SVG <path> layers."""
    by_color: Dict[str, List[Tuple[int, int, int, int]]] = defaultdict(list)
    color_order: List[str] = []
    for r_idx, row in enumerate(grid):
        c = 0
        n = len(row)
        while c < n:
            ch = row[c]
            if ch in palette:
                start = c
                while c < n and row[c] == ch:
                    c += 1
                col = palette[ch]
                if col not in by_color:
                    color_order.append(col)
                by_color[col].append((x + start * px, y + r_idx * px, (c - start) * px, px))
            else:
                c += 1
    body = "\n".join(_rects_to_path(by_color[col], col) for col in color_order)
    if group_attrs:
        return f"<g {group_attrs}>\n{body}\n</g>"
    return body


def pixel_frame(
    x: int,
    y: int,
    w: int,
    h: int,
    fill: str,
    border: str,
    inner_border: Optional[str] = None,
    corner_accent: Optional[str] = None,
    p: int = 4,
) -> str:
    """Draw an authentic 8-bit notched-corner pixel card frame."""
    parts = [
        f'<rect x="{x + p}" y="{y}" width="{w - 2 * p}" height="{h}" fill="{border}"/>',
        f'<rect x="{x}" y="{y + p}" width="{w}" height="{h - 2 * p}" fill="{border}"/>',
        f'<rect x="{x + p}" y="{y + p}" width="{w - 2 * p}" height="{h - 2 * p}" fill="{fill}"/>',
    ]
    if inner_border:
        b = max(2, p // 2)
        parts.append(
            _rects_to_path(
                [
                    (x + p, y + p, w - 2 * p, b),
                    (x + p, y + h - p - b, w - 2 * p, b),
                    (x + p, y + p, b, h - 2 * p),
                    (x + w - p - b, y + p, b, h - 2 * p),
                ],
                inner_border,
            )
        )
    if corner_accent:
        parts.append(
            _rects_to_path(
                [
                    (x + p, y + p, p, p),
                    (x + w - 2 * p, y + p, p, p),
                    (x + p, y + h - 2 * p, p, p),
                    (x + w - 2 * p, y + h - 2 * p, p, p),
                ],
                corner_accent,
            )
        )
    return "\n".join(parts)


def dither_band(x: int, y: int, w: int, px: int, color: str, rows: int = 2) -> str:
    """Authentic 16-bit checkerboard dither transition strip packed as one path."""
    rects: List[Tuple[int, int, int, int]] = []
    for r in range(rows):
        offset = (r % 2) * px
        cx = x + offset
        while cx + px <= x + w:
            rects.append((cx, y + r * px, px, px))
            cx += px * 2
    return _rects_to_path(rects, color)


def pixel_xp_bar(
    x: int,
    y: int,
    total: int,
    filled: int,
    bw: int,
    bh: int,
    gap: int,
    color: str,
    hi_color: str,
    empty_color: str = "#162033",
) -> str:
    """Segmented RPG XP/HP pixel block bar."""
    full_w = total * (bw + gap) - gap
    parts = [
        f'<rect x="{x - 3}" y="{y - 3}" width="{full_w + 6}" height="{bh + 6}" fill="#070b14"/>',
        f'<rect x="{x - 2}" y="{y - 2}" width="{full_w + 4}" height="{bh + 4}" fill="#1e293b"/>',
        f'<rect x="{x - 1}" y="{y - 1}" width="{full_w + 2}" height="{bh + 2}" fill="#090e1a"/>',
    ]
    lit_rects: List[Tuple[int, int, int, int]] = []
    hi_rects: List[Tuple[int, int, int, int]] = []
    empty_rects: List[Tuple[int, int, int, int]] = []
    for i in range(total):
        bx = x + i * (bw + gap)
        if i < filled:
            lit_rects.append((bx, y, bw, bh))
            hi_rects.append((bx, y, bw, 3))
        else:
            empty_rects.append((bx, y, bw, bh))
    if lit_rects:
        parts.append(_rects_to_path(lit_rects, color))
        parts.append(_rects_to_path(hi_rects, hi_color))
    if empty_rects:
        parts.append(_rects_to_path(empty_rects, empty_color))
    return "\n".join(parts)


def pixel_pill(x: int, y: int, label: str, accent: str, text_color: str = "#f8fafc", px: int = 2) -> Tuple[str, int]:
    """Compact notched pixel-art badge pill returning (svg_str, width)."""
    tw = text_width(label, px, tracking=1)
    w = tw + 30
    h = 26
    svg = "\n".join([
        f'<rect x="{x + 2}" y="{y}" width="{w - 4}" height="{h}" fill="{accent}"/>',
        f'<rect x="{x}" y="{y + 2}" width="{w}" height="{h - 4}" fill="{accent}"/>',
        f'<rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 4}" fill="#0b1120"/>',
        f'<rect x="{x + 7}" y="{y + 10}" width="6" height="6" fill="{accent}"/>',
        draw_bitmap_text(label, x + 20, y + 6, px=px, fill=text_color),
    ])
    return svg, w


# ---------------------------------------------------------------------------
# Hand-Crafted Pixel Sprites
# ---------------------------------------------------------------------------

# 36x28 16-bit Developer Workstation Diorama (px=6 -> 216x168)
WORKSTATION_SPRITE = [
    "....................................",
    "...........................LLLL.....",
    "..........................LGGGG.....",
    "..........................L...G.....",
    ".......MMMMMMMMMMMMMMMM...L.........",
    "......MSSSSSSSSSSSSSSSSM..L.........",
    "......MSCCCCCCCCCCCCCCSM..L.........",
    "......MSCEEEE..BBB..CCSM..L.........",
    "......MSC..AAAAA..EEEESM..L.........",
    "......MSCVVVV..BBBB...SM..L.........",
    "......MSCEEE..AAAA..BBSM..L.........",
    "......MSCCCCCCCCCCCCCCSM..L.........",
    "......MSSSSSSSSSSSSSSESM..L.........",
    ".......MMMMMMMMMMMMMMMM...L.........",
    ".............MMMM.........L.........",
    "............MMMMMM........L.........",
    "..PP.......MMMMMMMM......LLL........",
    ".PPPP...KKKKKKKKKKKK....WWWWW.......",
    ".PPPP..KkkkkkkkkkkkkK...WcccWW......",
    "..OO....KKKKKKKKKKKK....WcccW.W.....",
    "..OO....................WcccWW......",
    ".DDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDD.",
    ".DddddddddddddddddddddddddddddddddD.",
    ".DDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDD.",
    "..DD............................DD..",
    "..DD............................DD..",
    "..DD............................DD..",
    "....................................",
]

WORKSTATION_PAL = {
    "M": "#334155",  # Monitor bezel
    "S": "#090e1a",  # Monitor screen dark
    "C": "#0f172a",  # Monitor screen canvas
    "E": "#34d399",  # Emerald code line / LED
    "B": "#38bdf8",  # Cyan code line
    "A": "#fbbf24",  # Amber code line
    "V": "#c084fc",  # Violet code line
    "K": "#475569",  # Keyboard frame
    "k": "#94a3b8",  # Keys
    "D": "#78350f",  # Desk wood dark
    "d": "#92400e",  # Desk wood highlight
    "W": "#e2e8f0",  # Coffee mug ceramic
    "c": "#7c2d12",  # Coffee fill
    "P": "#10b981",  # Succulent plant leaves
    "O": "#b45309",  # Terracotta pot
    "L": "#64748b",  # Desk lamp stem
    "G": "#fde68a",  # Lamp shade warm glow
}

# 16x16 Pixel-Art Coder Avatar (headphones + glasses + emerald hoodie)
AVATAR_SPRITE = [
    "................",
    "....HHHHHHHH....",
    "...HHHHHHHHHH...",
    "..BHHHHHHHHHHB..",
    "..BHSSSSSSSSHB..",
    "..BSSGGGGGGSSB..",
    "..BSGEEGGEEGSB..",
    "..BSSGGGGGGSSB..",
    "...HSSSSSSSSHH..",
    "...HHSSMMSSHH...",
    "....UHHHHHHU....",
    "..UUUUCCCCUUUU..",
    ".UUUUUCCCCUUUUU.",
    ".UUUUCUUUUUCUUU.",
    ".UUUUUUUUUUUUUU.",
    "................",
]

AVATAR_PAL = {
    "H": "#1e293b",  # Hair dark
    "B": "#38bdf8",  # Headphones cyan accent
    "S": "#f3c6a5",  # Warm skin tone
    "G": "#0f172a",  # Glasses frame
    "E": "#38bdf8",  # Cyan monitor reflection in glasses
    "M": "#c08467",  # Smile / mouth shadow
    "U": "#065f46",  # Emerald developer hoodie
    "C": "#10b981",  # Hoodie drawstrings / collar highlight
}

# 8x8 Pixel Icons
ICONS_8X8: Dict[str, Tuple[List[str], Dict[str, str]]] = {
    "scroll": (
        [
            ".AAAAAA.",
            "AaaaaaaA",
            ".AaaaaA.",
            ".AaEEaA.",
            ".AaaaaA.",
            ".AaCCaA.",
            "AaaaaaaA",
            ".AAAAAA.",
        ],
        {"A": "#b45309", "a": "#fef3c7", "E": "#059669", "C": "#0284c7"},
    ),
    "sword": (
        [
            "......CC",
            ".....CcC",
            "....CcC.",
            "...CcC..",
            ".A.cC...",
            "..AA....",
            ".A..A...",
            "A.......",
        ],
        {"C": "#7dd3fc", "c": "#e0f2fe", "A": "#fbbf24"},
    ),
    "chest": (
        [
            "........",
            ".AAAAAA.",
            "AaaaaaaA",
            "AAYYYYAA",
            "AaYAAYaA",
            "AaaaaaaA",
            "AAAAAAAA",
            "........",
        ],
        {"A": "#92400e", "a": "#d97706", "Y": "#fde68a"},
    ),
    "radar": (
        [
            "..EEEE..",
            ".E....E.",
            "E..EE..E",
            "E.EeeE.E",
            "E.EeeE.E",
            "E..EE..E",
            ".E....E.",
            "..EEEE..",
        ],
        {"E": "#10b981", "e": "#6ee7b7"},
    ),
    "signal": (
        [
            ".C....C.",
            "C..CC..C",
            "C.C..C.C",
            "...AA...",
            "...AA...",
            "..AAAA..",
            ".AA..AA.",
            "AA....AA",
        ],
        {"C": "#38bdf8", "A": "#f59e0b"},
    ),
    "folder": (
        [
            "........",
            ".AAA....",
            "AAAAAAAA",
            "AaaaaaaA",
            "AaaaaaaA",
            "AaaaaaaA",
            "AAAAAAAA",
            "........",
        ],
        {"A": "#d97706", "a": "#fbbf24"},
    ),
    "wrench": (
        [
            "..CCC...",
            ".C...C..",
            "..C.CC..",
            "...CC...",
            "..CC....",
            ".CC.....",
            "CC......",
            "........",
        ],
        {"C": "#38bdf8"},
    ),
    "star": (
        [
            "...AA...",
            "...AA...",
            "AAAAAAAA",
            ".AAAAAA.",
            "..AAAA..",
            ".AA..AA.",
            "AA....AA",
            "........",
        ],
        {"A": "#fbbf24"},
    ),
    "clock": (
        [
            "..VVVV..",
            ".V....V.",
            "V..VV..V",
            "V..VV..V",
            "V..VVV.V",
            "V......V",
            ".V....V.",
            "..VVVV..",
        ],
        {"V": "#a78bfa"},
    ),
    "heart": (
        [
            "........",
            ".RR..RR.",
            "RRRRRRRR",
            "RRRRRRRR",
            ".RRRRRR.",
            "..RRRR..",
            "...RR...",
            "........",
        ],
        {"R": "#f43f5e"},
    ),
}


def draw_icon(name: str, x: int, y: int, px: int = 3) -> str:
    grid, pal = ICONS_8X8[name]
    return draw_sprite(grid, x, y, px, pal)


# ---------------------------------------------------------------------------
# 1. Hero Banner SVG (900 x 284)
# ---------------------------------------------------------------------------
def build_hero_banner() -> str:
    W, H = 900, 284
    parts: List[str] = []

    parts.append(pixel_frame(0, 0, W, H, fill="#070b14", border="#1e293b", corner_accent="#34d399", p=4))

    # Layered 16-bit midnight sky bands
    for bx, by, bw, bh, col in [
        (6, 6, 888, 56, "#070c18"),
        (6, 62, 888, 54, "#0b1326"),
        (6, 116, 888, 56, "#101b36"),
        (6, 172, 888, 52, "#142342"),
        (6, 224, 888, 54, "#0b1120"),
    ]:
        parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{col}"/>')

    # Authentic pixel dither transitions
    parts.append(dither_band(6, 58, 888, 4, "#0b1326", rows=2))
    parts.append(dither_band(6, 112, 888, 4, "#101b36", rows=2))
    parts.append(dither_band(6, 168, 888, 4, "#142342", rows=2))

    # Pixel Crescent Moon
    moon_grid = [
        "...YYYY...",
        "..YYYYYY..",
        ".YYYYY....",
        "YYYYY.....",
        "YYYY......",
        "YYYYY.....",
        ".YYYYY....",
        "..YYYYYY..",
        "...YYYY...",
    ]
    parts.append(draw_sprite(moon_grid, 822, 20, 4, {"Y": "#fde68a"}))

    # Twinkling Pixel Stars
    stars_a = [(486, 22), (618, 28), (748, 24), (566, 64), (792, 70), (382, 20)]
    stars_b = [(442, 38), (542, 38), (684, 20), (710, 52), (602, 84), (866, 78)]
    star_core = [(sx, sy, 4, 4) for sx, sy in stars_a]
    star_glow = []
    for sx, sy in stars_a:
        star_glow.extend([(sx - 4, sy, 4, 4), (sx + 4, sy, 4, 4), (sx, sy - 4, 4, 4), (sx, sy + 4, 4, 4)])
    parts.append(f'<g class="star-a">{_rects_to_path(star_core, "#f8fafc")}<g opacity="0.5">{_rects_to_path(star_glow, "#38bdf8")}</g></g>')
    parts.append(f'<g class="star-b">{_rects_to_path([(sx, sy, 4, 4) for sx, sy in stars_b], "#cbd5e1")}</g>')

    # Subtle Drifting Pixel Clouds
    cloud = ["....CCCC....", "..CCCCCCCC..", ".CCCCCCCCCC.", "CCCCCCCCCCCC"]
    parts.append('<g class="cloud-drift" opacity="0.22">')
    parts.append(draw_sprite(cloud, 588, 42, 4, {"C": "#7dd3fc"}))
    parts.append(draw_sprite(cloud, 722, 72, 3, {"C": "#94a3b8"}))
    parts.append("</g>")

    # Meghalaya-Inspired Stepped Pixel Mountain Silhouette
    mt_far = [
        (6, 212, 888, 16),
        (24, 200, 120, 12), (48, 188, 72, 12), (68, 178, 32, 10),
        (210, 198, 150, 14), (242, 186, 86, 12), (268, 176, 36, 10),
        (430, 196, 180, 16), (470, 182, 100, 14), (502, 170, 40, 12),
        (710, 194, 176, 18), (754, 180, 96, 14), (786, 168, 36, 12),
    ]
    parts.append(_rects_to_path(mt_far, "#172546"))

    # Foreground dark ground strip + horizon pixel accents
    parts.append('<rect x="6" y="220" width="888" height="58" fill="#0b1120"/>')
    parts.append('<rect x="6" y="220" width="888" height="4" fill="#1e293b"/>')
    emerald_ticks = [(gx, 220, 12, 4) for gx in range(14, 884, 72)]
    parts.append(_rects_to_path(emerald_ticks, "#10b981"))

    # --- LEFT CONTENT COLUMN ---
    # Live status pill (dynamically sized so text never overflows!)
    status_txt = "PLAYER 01 // BUILDING LIVE"
    status_w = text_width(status_txt, 2) + 46
    parts.append(pixel_frame(36, 22, status_w, 28, fill="#090e1a", border="#1e293b", p=2))
    parts.append('<rect class="pulse-led" x="48" y="32" width="8" height="8" fill="#34d399"/>')
    parts.append(draw_bitmap_text(status_txt, 66, 29, px=2, fill="#a7f3d0"))

    # Giant Crisp 16-Bit Pixel Name: MEGHRAJ DHAKAL
    parts.append(
        draw_bitmap_text(
            "MEGHRAJ DHAKAL",
            x=36,
            y=66,
            px=5,
            fill="#a7f3d0",
            top_tint="#f8fafc",
            shadow="#064e3b",
            shadow_dx=1,
            shadow_dy=1,
            tracking=1,
        )
    )

    # Subtitle
    parts.append(
        draw_bitmap_text(
            "FULL-STACK & BACKEND ENGINEER // CS @ USTM",
            x=36,
            y=116,
            px=2,
            fill="#38bdf8",
            shadow="#082f49",
            shadow_dx=1,
            shadow_dy=1,
        )
    )

    # Retro Terminal Bar (x=36, y=146, w=546, h=54)
    parts.append(pixel_frame(36, 146, 546, 54, fill="#090e1a", border="#334155", inner_border="#1e293b", p=3))
    parts.append('<rect x="48" y="155" width="6" height="6" fill="#ef4444"/>')
    parts.append('<rect x="58" y="155" width="6" height="6" fill="#f59e0b"/>')
    parts.append('<rect x="68" y="155" width="6" height="6" fill="#10b981"/>')
    parts.append(draw_bitmap_text("TERMINAL // NE-INDIA.SH", 84, 154, px=1, fill="#94a3b8"))
    parts.append('<rect x="42" y="165" width="534" height="2" fill="#1e293b"/>')

    cmd_text = "> SHIPPING JAVA 25, PYTHON & WEB3 SYSTEMS"
    parts.append(draw_bitmap_text(cmd_text, 48, 174, px=2, fill="#e2e8f0"))
    cur_x = 48 + text_width(cmd_text, 2) + 6
    parts.append(f'<rect class="cursor-blink" x="{cur_x}" y="174" width="10" height="14" fill="#34d399"/>')

    # Bottom Crisp Pixel Skill Pills (compact labels fit cleanly x=36..584!)
    pills = [
        ("JAVA 25", "#10b981"),
        ("SPRING", "#34d399"),
        ("PYTHON", "#38bdf8"),
        ("PGSQL", "#a78bfa"),
        ("SOLIDITY", "#f59e0b"),
    ]
    px_cursor = 36
    for label, acc in pills:
        p_svg, pw = pixel_pill(px_cursor, 236, label, acc, px=2)
        parts.append(p_svg)
        px_cursor += pw + 8

    # --- RIGHT HERO DIORAMA: 16-Bit Developer Workstation ---
    parts.append('<rect x="730" y="96" width="84" height="58" fill="#fbbf24" opacity="0.06"/>')
    parts.append('<rect x="742" y="106" width="60" height="40" fill="#fbbf24" opacity="0.09"/>')
    parts.append('<rect x="654" y="102" width="112" height="72" fill="#10b981" opacity="0.09"/>')

    # Pixel Workstation Sprite (36x28 at px=6 -> 216x168 at x=642, y=78)
    parts.append(draw_sprite(WORKSTATION_SPRITE, 642, 78, 6, WORKSTATION_PAL))

    # Animated monitor cursor on mini screen
    parts.append('<rect class="cursor-blink" x="720" y="144" width="12" height="6" fill="#34d399"/>')

    # Animated Rising Coffee Steam Pixels
    parts.append('<g class="steam-1"><rect x="794" y="168" width="6" height="6" fill="#cbd5e1" opacity="0.65"/><rect x="800" y="156" width="6" height="6" fill="#cbd5e1" opacity="0.4"/></g>')
    parts.append('<g class="steam-2"><rect x="806" y="164" width="6" height="6" fill="#e2e8f0" opacity="0.55"/><rect x="800" y="148" width="6" height="6" fill="#e2e8f0" opacity="0.3"/></g>')

    # Station plaque cleanly aligned under workstation (far right of pills!)
    station_lbl = "LVL 27 DEV STATION"
    sx = 864 - text_width(station_lbl, 2)
    parts.append(draw_bitmap_text(station_lbl, sx, 242, px=2, fill="#94a3b8"))

    style = """
    <style>
      .cursor-blink { animation: blink 1.1s steps(1, end) infinite; }
      .pulse-led { animation: pulse 2s steps(2, end) infinite; }
      .star-a { animation: twinkle 3.2s steps(2, end) infinite; }
      .star-b { animation: twinkle 4.4s steps(2, end) 1.2s infinite; }
      .steam-1 { animation: rise 2.4s steps(4, end) infinite; }
      .steam-2 { animation: rise 2.4s steps(4, end) 1.2s infinite; }
      .cloud-drift { animation: drift 12s steps(6, end) infinite alternate; }
      @keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }
      @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
      @keyframes twinkle { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
      @keyframes rise { 0% { transform: translateY(4px); opacity: 0.7; } 100% { transform: translateY(-10px); opacity: 0; } }
      @keyframes drift { 0% { transform: translateX(0px); } 100% { transform: translateX(12px); } }
      @media (prefers-reduced-motion: reduce) {
        .cursor-blink, .pulse-led, .star-a, .star-b, .steam-1, .steam-2, .cloud-drift { animation: none; }
      }
    </style>
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Meghraj Dhakal - Full-Stack and Backend Engineer 16-Bit Pixel Studio Banner">\n'
        f"{style}\n"
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# 2. RPG Character Sheet / Player Card SVG (900 x 244)
# ---------------------------------------------------------------------------
def build_player_card() -> str:
    W, H = 900, 244
    parts: List[str] = []

    parts.append(pixel_frame(0, 0, W, H, fill="#0b1120", border="#1e293b", inner_border="#141e33", corner_accent="#38bdf8", p=4))

    # Top RPG Title Strip inside card
    parts.append('<rect x="10" y="10" width="880" height="28" fill="#0f172a"/>')
    parts.append('<rect x="10" y="38" width="880" height="2" fill="#1e293b"/>')
    parts.append(draw_bitmap_text("CHARACTER SHEET // @MEGHRAJDHAKAL", 24, 17, px=2, fill="#34d399"))
    right_hdr = "S-RANK BUILDER // IST"
    parts.append(draw_bitmap_text(right_hdr, W - 24 - text_width(right_hdr, 2), 17, px=2, fill="#94a3b8"))

    # --- LEFT PANEL: Portrait + RPG Bio Stats (x=20..458, w=438) ---
    parts.append(pixel_frame(20, 50, 438, 174, fill="#090e1a", border="#1e293b", p=3))

    # Compact Crisp Portrait Frame (x=34, y=64, 78x78 -> 16x16 avatar at px=4 = 64x64)
    parts.append(pixel_frame(34, 64, 78, 78, fill="#111c33", border="#34d399", p=3))
    parts.append(draw_sprite(AVATAR_SPRITE, 41, 71, 4, AVATAR_PAL))

    # Nameplate under portrait
    parts.append(pixel_frame(34, 148, 78, 22, fill="#0f172a", border="#334155", p=2))
    nm = "MEGHRAJ"
    parts.append(draw_bitmap_text(nm, 34 + (78 - text_width(nm, 1)) // 2, 155, px=1, fill="#fbbf24"))

    # HP / MP mini pixel gauges under nameplate
    parts.append(draw_bitmap_text("HP 100/100", 34, 178, px=1, fill="#34d399"))
    parts.append('<rect x="34" y="188" width="78" height="6" fill="#064e3b"/>')
    parts.append('<rect x="34" y="188" width="74" height="6" fill="#10b981"/>')
    parts.append(draw_bitmap_text("XP LVL 27", 34, 199, px=1, fill="#38bdf8"))
    parts.append('<rect x="34" y="209" width="78" height="6" fill="#0c4a6e"/>')
    parts.append('<rect x="34" y="209" width="62" height="6" fill="#38bdf8"/>')

    # Character Metadata Rows (x=126..446 -> values start at x=204, max 19 chars = 226px -> ends at 430!)
    bio_rows = [
        ("ROLE", "FULL-STACK & BACKEND", "#f8fafc"),
        ("GUILD", "USTM // CS STUDENT", "#38bdf8"),
        ("EXP", "2+ YRS (2X INTERN)", "#fbbf24"),
        ("FOCUS", "JAVA, PY, AI & WEB3", "#34d399"),
        ("SHIPS", "RENDER, VERCEL, CI", "#c4b5fd"),
    ]
    ry = 66
    for key, val, vcol in bio_rows:
        parts.append(draw_bitmap_text(key, 126, ry, px=2, fill="#64748b"))
        parts.append(draw_bitmap_text(":", 190, ry, px=2, fill="#334155"))
        parts.append(draw_bitmap_text(val, 204, ry, px=2, fill=vcol))
        ry += 29

    # --- RIGHT PANEL: Segmented Pixel Skill Mastery Bars (x=470..880, w=410) ---
    parts.append(pixel_frame(470, 50, 410, 174, fill="#090e1a", border="#1e293b", p=3))
    parts.append(draw_bitmap_text("SKILL ATTRIBUTES // XP MATRIX", 486, 62, px=2, fill="#fbbf24"))
    parts.append('<rect x="484" y="80" width="382" height="2" fill="#1e293b"/>')

    # 16 blocks * (10 + 2) - 2 = 190px wide -> bar x=596..786, pct at x=804..840!
    skills = [
        ("BACKEND", 15, "#10b981", "#6ee7b7", "92%"),
        ("DATA/DB", 14, "#38bdf8", "#7dd3fc", "85%"),
        ("WEB UI", 13, "#f59e0b", "#fde68a", "82%"),
        ("DEVOPS", 13, "#a78bfa", "#ddd6fe", "80%"),
        ("AI/WEB3", 12, "#f472b6", "#fbcfe8", "75%"),
    ]
    sy = 92
    for label, filled, col, hi, pct in skills:
        parts.append(draw_bitmap_text(label, 486, sy + 2, px=2, fill="#e2e8f0"))
        parts.append(pixel_xp_bar(598, sy + 1, total=16, filled=filled, bw=10, bh=14, gap=2, color=col, hi_color=hi))
        parts.append(draw_bitmap_text(pct, 810, sy + 2, px=2, fill=col))
        sy += 26

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Meghraj Dhakal RPG Character Sheet and Skill Matrix">\n'
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# 3. Auto-Updating Live GitHub Telemetry Card SVG (900 x 236)
# ---------------------------------------------------------------------------
DEFAULT_TELEMETRY = {
    "public_repos": 27,
    "original_repos": 26,
    "total_stars": 3,
    "coding_since": "2024",
    "updated_date": "2026-12-03",
    # Exact byte-weighted breakdown across top 8 engineering repositories
    "languages": [
        ("JAVA", 34, "#f59e0b"),
        ("HTML/SSR", 26, "#10b981"),
        ("PYTHON", 24, "#38bdf8"),
        ("JS / TS", 8, "#a78bfa"),
        ("CSS/OPS", 8, "#f472b6"),
    ],
    "recent_builds": [
        ("CA_FIRM", "JAVA 25 / SPRING", "2026-12"),
        ("PAYROLLX", "PYTHON / FLASK", "2026-11"),
        ("PROMPT_WARS", "JS / E-COMMERCE", "2026-11"),
    ],
}


def fetch_live_telemetry(username: str = "MeghrajDhakal") -> dict:
    """Fetch live profile & repo metrics from GitHub API (uses GITHUB_TOKEN if available)."""
    headers = {"User-Agent": "MeghrajDhakal-Pixel-Profile", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def _get(url: str):
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    user = _get(f"https://api.github.com/users/{username}")
    repos = _get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed")

    non_forks = [r for r in repos if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in non_forks)
    coding_since = str(user.get("created_at", "2024"))[:4]

    lang_bytes: Dict[str, int] = {}
    candidate_repos = [r for r in non_forks if r["name"].lower() != username.lower()]
    for r in candidate_repos[:12]:
        try:
            lb = _get(r["languages_url"])
            for k, v in lb.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except Exception:
            pass

    buckets: Dict[str, int] = {}
    for k, v in lang_bytes.items():
        if k in ("JavaScript", "TypeScript"):
            buckets["JS / TS"] = buckets.get("JS / TS", 0) + v
        elif k == "HTML":
            buckets["HTML/SSR"] = buckets.get("HTML/SSR", 0) + v
        elif k == "Java":
            buckets["JAVA"] = buckets.get("JAVA", 0) + v
        elif k == "Python":
            buckets["PYTHON"] = buckets.get("PYTHON", 0) + v
        else:
            buckets["CSS/OPS"] = buckets.get("CSS/OPS", 0) + v

    palette_map = {
        "JAVA": "#f59e0b",
        "HTML/SSR": "#10b981",
        "PYTHON": "#38bdf8",
        "JS / TS": "#a78bfa",
        "CSS/OPS": "#f472b6",
    }
    total_b = sum(buckets.values()) or 1
    sorted_langs = sorted(buckets.items(), key=lambda x: -x[1])[:5]
    lang_list = [(k, max(1, round((v / total_b) * 100)), palette_map.get(k, "#94a3b8")) for k, v in sorted_langs]

    recent_builds = []
    for r in candidate_repos[:3]:
        name = r["name"].upper().replace("-", "_")[:13]
        lang = (r.get("language") or "CODE").upper()[:14]
        pushed = (r.get("pushed_at") or "")[:7]
        recent_builds.append((name, lang, pushed))

    return {
        "public_repos": int(user.get("public_repos", len(repos))),
        "original_repos": len(non_forks),
        "total_stars": total_stars,
        "coding_since": coding_since,
        "updated_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "languages": lang_list or DEFAULT_TELEMETRY["languages"],
        "recent_builds": recent_builds or DEFAULT_TELEMETRY["recent_builds"],
    }


def build_telemetry_card(data: dict) -> str:
    W, H = 900, 236
    parts: List[str] = []

    parts.append(pixel_frame(0, 0, W, H, fill="#0b1120", border="#1e293b", inner_border="#141e33", corner_accent="#10b981", p=4))

    # Top Header Bar
    parts.append('<rect x="10" y="10" width="880" height="28" fill="#0f172a"/>')
    parts.append('<rect x="10" y="38" width="880" height="2" fill="#1e293b"/>')
    parts.append(draw_bitmap_text("GITHUB TELEMETRY HUD // LIVE METRICS", 24, 17, px=2, fill="#38bdf8"))
    sync_txt = f"SYNCED: {data['updated_date']}"
    parts.append(draw_bitmap_text(sync_txt, W - 24 - text_width(sync_txt, 2), 17, px=2, fill="#94a3b8"))

    # 4 Top KPI Pixel Tiles (y=48, h=64)
    kpis = [
        ("folder", "PUBLIC REPOS", str(data["public_repos"]), "#fbbf24"),
        ("wrench", "ORIGINAL BUILDS", str(data["original_repos"]), "#38bdf8"),
        ("star", "TOTAL STARS", str(data["total_stars"]), "#34d399"),
        ("clock", "ACTIVE SINCE", str(data["coding_since"]), "#a78bfa"),
    ]
    tile_w = 204
    gap = 14
    tx = 20
    for icon_name, label, val, col in kpis:
        parts.append(pixel_frame(tx, 48, tile_w, 64, fill="#090e1a", border="#1e293b", p=3))
        parts.append(draw_icon(icon_name, tx + 14, 68, px=3))
        parts.append(draw_bitmap_text(val, tx + 48, 59, px=3, fill=col, shadow="#070b14"))
        parts.append(draw_bitmap_text(label, tx + 48, 88, px=1, fill="#cbd5e1"))
        tx += tile_w + gap

    # Bottom Left: Core Stack Byte Distribution (x=20, y=122, w=424, h=100)
    parts.append(pixel_frame(20, 122, 424, 100, fill="#090e1a", border="#1e293b", p=3))
    parts.append(draw_bitmap_text("CORE ENGINEERING LANGUAGES", 34, 134, px=2, fill="#e2e8f0"))

    bar_x, bar_y, bar_w, bar_h = 34, 158, 392, 16
    parts.append(f'<rect x="{bar_x - 2}" y="{bar_y - 2}" width="{bar_w + 4}" height="{bar_h + 4}" fill="#1e293b"/>')
    parts.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="#0f172a"/>')

    total_pct = sum(x[1] for x in data["languages"]) or 100
    cx = bar_x
    for idx, (lname, pct, col) in enumerate(data["languages"]):
        seg_w = int(round((pct / total_pct) * bar_w))
        if idx == len(data["languages"]) - 1:
            seg_w = max(4, (bar_x + bar_w) - cx)
        if seg_w > 2:
            parts.append(f'<rect x="{cx}" y="{bar_y}" width="{seg_w - 2}" height="{bar_h}" fill="{col}"/>')
            parts.append(f'<rect x="{cx}" y="{bar_y}" width="{seg_w - 2}" height="4" fill="#ffffff" opacity="0.25"/>')
        cx += seg_w

    for idx, (lname, pct, col) in enumerate(data["languages"]):
        row = idx // 3
        col_i = idx % 3
        lx = 34 + col_i * 134
        ly = 184 + row * 18
        parts.append(f'<rect x="{lx}" y="{ly + 1}" width="8" height="8" fill="{col}"/>')
        parts.append(draw_bitmap_text(f"{lname} {pct}%", lx + 14, ly + 1, px=1, fill="#e2e8f0"))

    # Bottom Right: Active Build Radar (x=458, y=122, w=422, h=100)
    parts.append(pixel_frame(458, 122, 422, 100, fill="#090e1a", border="#1e293b", p=3))
    parts.append(draw_bitmap_text("ACTIVE BUILD RADAR", 472, 134, px=2, fill="#34d399"))
    parts.append('<rect class="pulse-led" x="854" y="136" width="8" height="8" fill="#34d399"/>')

    by = 159
    dot_cols = ["#34d399", "#38bdf8", "#fbbf24"]
    for idx, (rname, rstack, rdate) in enumerate(data["recent_builds"][:3]):
        dc = dot_cols[idx % len(dot_cols)]
        parts.append(f'<rect x="472" y="{by + 1}" width="6" height="6" fill="{dc}"/>')
        parts.append(draw_bitmap_text(rname, 486, by, px=1, fill="#f8fafc"))
        parts.append(draw_bitmap_text(rstack, 606, by, px=1, fill=dc))
        parts.append(draw_bitmap_text(rdate, 816, by, px=1, fill="#94a3b8"))
        by += 20

    style = """
    <style>
      .pulse-led { animation: pulse 2s steps(2, end) infinite; }
      @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
      @media (prefers-reduced-motion: reduce) { .pulse-led { animation: none; } }
    </style>
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Meghraj Dhakal Live GitHub Telemetry Card">\n'
        f"{style}\n"
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# 4. Crisp Section Header Ribbons (900 x 44)
# ---------------------------------------------------------------------------
def build_section_header(icon: str, code: str, title: str, accent: str) -> str:
    W, H = 900, 44
    parts: List[str] = []
    parts.append(pixel_frame(0, 0, W, H, fill="#0b1120", border="#1e293b", p=3))
    parts.append(f'<rect x="6" y="6" width="6" height="{H - 12}" fill="{accent}"/>')
    parts.append(draw_icon(icon, 22, 10, px=3))
    parts.append(draw_bitmap_text(code, 56, 15, px=2, fill=accent))
    parts.append(draw_bitmap_text("//", 88, 15, px=2, fill="#475569"))
    parts.append(draw_bitmap_text(title, 120, 15, px=2, fill="#f8fafc"))

    end_text_x = 120 + text_width(title, 2) + 18
    dx = max(end_text_x, 380)
    dots = []
    while dx < W - 26:
        dots.append((dx, 20, 6, 4))
        dx += 12
    parts.append(_rects_to_path(dots, "#1e293b"))
    parts.append(f'<rect x="{W - 20}" y="18" width="8" height="8" fill="{accent}"/>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{escape(title)}">\n'
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# 5. Animated Pixel Divider (900 x 16)
# ---------------------------------------------------------------------------
def build_pixel_divider() -> str:
    W, H = 900, 16
    dots = [(x, 6, 6, 4) for x in range(8, 412, 12)] + [(x, 6, 6, 4) for x in range(490, 892, 12)]
    parts = [
        _rects_to_path(dots, "#1e293b"),
        _rects_to_path([(424, 6, 8, 4), (468, 6, 8, 4)], "#065f46"),
        '<g class="gem-pulse">',
        '<rect x="448" y="0" width="4" height="16" fill="#34d399"/>',
        '<rect x="444" y="4" width="12" height="8" fill="#10b981"/>',
        '<rect x="440" y="6" width="20" height="4" fill="#34d399"/>',
        '<rect x="448" y="6" width="4" height="4" fill="#f8fafc"/>',
        "</g>",
    ]
    style = """
    <style>
      .gem-pulse { animation: pulse 2.4s steps(2, end) infinite; }
      @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.45; } }
      @media (prefers-reduced-motion: reduce) { .gem-pulse { animation: none; } }
    </style>
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Pixel divider">\n'
        f"{style}\n"
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


# ---------------------------------------------------------------------------
# 6. Retro Arcade Footer (900 x 92)
# ---------------------------------------------------------------------------
def build_pixel_footer() -> str:
    W, H = 900, 92
    parts: List[str] = []
    parts.append(pixel_frame(0, 0, W, H, fill="#0b1120", border="#1e293b", corner_accent="#fbbf24", p=4))

    trim_e = [(x, 8, 8, 4) for x in range(12, W - 12, 16)]
    trim_s = [(x + 8, 8, 8, 4) for x in range(12, W - 12, 16)]
    parts.append(f'<g opacity="0.55">{_rects_to_path(trim_e, "#10b981")}</g>')
    parts.append(_rects_to_path(trim_s, "#1e293b"))

    main_msg = "PRESS START TO COLLABORATE"
    mw = text_width(main_msg, 3)
    mx = (W - mw) // 2
    parts.append(draw_bitmap_text(main_msg, mx, 24, px=3, fill="#fde68a", top_tint="#ffffff", shadow="#92400e"))

    parts.append(draw_icon("heart", mx - 38, 22, px=3))
    parts.append(draw_icon("heart", mx + mw + 14, 22, px=3))

    sub = "CRAFTED IN 16-BIT PIXELS BY MEGHRAJ DHAKAL  •  SAVE COMPLETE [OK]"
    sw = text_width(sub, 2)
    sx = (W - sw) // 2
    parts.append(draw_bitmap_text(sub, sx, 60, px=2, fill="#94a3b8"))
    parts.append(f'<rect class="blink" x="{sx + sw + 6}" y="60" width="8" height="14" fill="#34d399"/>')

    style = """
    <style>
      .blink { animation: blink 1.1s steps(1, end) infinite; }
      @keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }
      @media (prefers-reduced-motion: reduce) { .blink { animation: none; } }
    </style>
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Press Start to Collaborate - Meghraj Dhakal">\n'
        f"{style}\n"
        f'<g shape-rendering="crispEdges">\n'
        + "\n".join(parts)
        + "\n</g>\n</svg>\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 16-bit pixel SVGs for MeghrajDhakal profile.")
    parser.add_argument(
        "--update-telemetry",
        action="store_true",
        help="Query GitHub API for live metrics before writing telemetry-card.svg",
    )
    parser.add_argument("--username", default="MeghrajDhakal", help="GitHub username")
    args = parser.parse_args()

    ASSETS.mkdir(parents=True, exist_ok=True)
    HEADERS_DIR.mkdir(parents=True, exist_ok=True)

    if args.update_telemetry:
        try:
            telemetry = fetch_live_telemetry(args.username)
            print(f"[ok] Fetched live telemetry for @{args.username}: {telemetry['public_repos']} repos, {telemetry['total_stars']} stars")
        except Exception as exc:
            print(f"[warn] Could not fetch live telemetry ({exc}); falling back to defaults.", file=sys.stderr)
            telemetry = DEFAULT_TELEMETRY
        (ASSETS / "telemetry-card.svg").write_text(build_telemetry_card(telemetry), encoding="utf-8")
        print(f"[ok] Updated {ASSETS / 'telemetry-card.svg'}")
        return 0

    files = {
        ASSETS / "hero-banner.svg": build_hero_banner(),
        ASSETS / "player-card.svg": build_player_card(),
        ASSETS / "telemetry-card.svg": build_telemetry_card(DEFAULT_TELEMETRY),
        ASSETS / "pixel-divider.svg": build_pixel_divider(),
        ASSETS / "pixel-footer.svg": build_pixel_footer(),
        HEADERS_DIR / "quest-log.svg": build_section_header("scroll", "01", "CHARACTER SHEET & QUEST LOG", "#34d399"),
        HEADERS_DIR / "featured-builds.svg": build_section_header("sword", "02", "FEATURED PRODUCTION BUILDS", "#fbbf24"),
        HEADERS_DIR / "tech-inventory.svg": build_section_header("chest", "03", "TECH STACK INVENTORY", "#38bdf8"),
        HEADERS_DIR / "telemetry.svg": build_section_header("radar", "04", "LIVE GITHUB TELEMETRY & ARCADE", "#a78bfa"),
        HEADERS_DIR / "connect.svg": build_section_header("signal", "05", "CO-OP & CONNECT", "#f472b6"),
    }

    for path, content in files.items():
        path.write_text(content, encoding="utf-8")
        print(f"[ok] Wrote {path.relative_to(ROOT)} ({len(content):,} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
