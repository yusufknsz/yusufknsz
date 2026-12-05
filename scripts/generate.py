#!/usr/bin/env python3
"""Builds the pixel-art profile cards in assets/ from aggregate GitHub data.

Privacy rule: this repository and its Actions logs are public. Only totals leave
this script. Never write or print a repository name, description or API response.

Usage:
  python scripts/generate.py           real data (needs PROFILE_TOKEN)
  python scripts/generate.py --empty   placeholder cards shown before the first sync
  python scripts/generate.py --demo    random numbers into preview/ (never commit)
"""
import datetime as dt
import json
import math
import os
import random
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config" / "profile.json").read_text(encoding="utf-8"))

W = 840
BG, PANEL, LINE, TEXT, DIM = "#0d1117", "#161d29", "#33475b", "#f4f1de", "#8b9bab"
GOLD, GREEN, CYAN, BLUE, ORANGE, RED = "#ffcd55", "#6ee77a", "#5ad1e6", "#5b9dff", "#ff9f45", "#ff6b5e"
BARS = [GOLD, CYAN, GREEN, BLUE, ORANGE, RED]
HEAT = ["#1b2432", "#1f5c46", "#2f9e5b", "#6ee77a", "#d4ff8f"]

# 5x7 bitmap font, one string per row.
FONT = {k: v.split() for k, v in {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    " ": "..... ..... ..... ..... ..... ..... .....",
    ".": "..... ..... ..... ..... ..... .##.. .##..",
    ",": "..... ..... ..... ..... .##.. ..#.. .#...",
    ":": "..... .##.. .##.. ..... .##.. .##.. .....",
    "-": "..... ..... ..... .###. ..... ..... .....",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "%": "##..# ##.#. ...#. ..#.. .#... .#.## #..##",
    "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    ">": ".#... ..#.. ...#. ....# ...#. ..#.. .#...",
    "(": "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ")": ".#... ..#.. ...#. ...#. ...#. ..#.. .#...",
    "&": ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    "'": "..#.. ..#.. ..... ..... ..... ..... .....",
}.items()}

def clean(value):
    """Upper-cases text and folds Turkish letters so the bitmap font can draw it."""
    table = str.maketrans("çğıİöşüÇĞÖŞÜ", "cgiIosuCGOSU")
    return "".join(c if c in FONT else "?" for c in str(value).translate(table).upper())


def width(value, size):
    return max(len(clean(value)) * 6 - 1, 0) * size


def text(x, y, value, size=2, color=None, anchor="start"):
    color = color or TEXT
    value = clean(value)
    if anchor == "end":
        x -= width(value, size)
    elif anchor == "middle":
        x -= width(value, size) // 2
    path = []
    for i, char in enumerate(value):
        for row, line in enumerate(FONT[char]):
            for col, bit in enumerate(line):
                if bit == "#":
                    path.append(f"M{x + (i * 6 + col) * size} {y + row * size}h{size}v{size}h-{size}z")
    return f'<path fill="{color}" d="{"".join(path)}"/>' if path else ""


def rect(x, y, w, h, color, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"{extra}/>'


def window(height, title):
    """Frame with stepped pixel corners and a title."""
    return "".join([
        rect(4, 0, W - 8, height, LINE), rect(0, 4, W, height - 8, LINE),
        rect(8, 4, W - 16, height - 8, BG), rect(4, 8, W - 8, height - 16, BG),
        rect(20, 20, 8, 14, GOLD), text(40, 20, title, 2, GOLD),
        rect(20, 44, W - 40, 2, LINE),
    ])


SHIP = """
.rr.........
.rrr........
..cccc......
yoccccccc...
yyccccwwccc.
yoccccccc...
..cccc......
.rrr........
.rr.........
"""
SHIP_COLORS = {"r": RED, "c": CYAN, "w": TEXT, "y": GOLD, "o": ORANGE}

STYLE = """<style>
.in{animation:in .25s steps(1,end) both}
.run{animation:in .25s steps(1,end) both,wave 6s linear infinite}
.grow{animation:in .25s steps(1,end) both,wave 7s linear infinite}
.blink{animation:blink 1s steps(2,start) infinite}
.twinkle{animation:twinkle 2.4s steps(3,end) infinite}
.ship{animation:bob 1.6s steps(4,end) infinite alternate}
.flame{animation:blink .3s steps(2,start) infinite}
.stars{animation:drift 9s linear infinite}
.coin{animation:fly 4s linear infinite both}
.drop{animation:drop .5s ease-out both}
.hop{animation:hop 6s ease-in-out infinite}
.laser{animation:laser 4s linear infinite both}
.rock{animation:rock 4s linear infinite both}
.quake{animation:quake 4s linear infinite}
.score{animation:score 1.333s ease-out infinite both}
.spin{animation:spin .8s steps(4,end) infinite alternate;transform-box:fill-box;transform-origin:center}
@keyframes in{from{opacity:0}to{opacity:1}}
@keyframes wave{0%,8%,100%{opacity:1}3%{opacity:.35}}
@keyframes blink{to{visibility:hidden}}
@keyframes twinkle{50%{opacity:.15}}
@keyframes bob{from{transform:translateY(-6px)}to{transform:translateY(8px)}}
@keyframes drift{to{transform:translateX(-342px)}}
@keyframes fly{0%{transform:translateX(0);opacity:0}3%{opacity:1}100%{transform:translateX(-214px);opacity:1}}
@keyframes drop{0%{opacity:0;transform:translateY(-22px)}60%{opacity:1;transform:translateY(4px)}80%{transform:translateY(-2px)}100%{opacity:1;transform:translateY(0)}}
@keyframes hop{0%,8%,100%{transform:translateY(0)}3%{transform:translateY(-8px)}6%{transform:translateY(2px)}}
@keyframes laser{0%{transform:translateX(0);opacity:1}19%{transform:translateX(150px);opacity:1}20%,100%{opacity:0}}
@keyframes rock{0%{transform:translateX(40px);opacity:1}20%{transform:translateX(0);opacity:1}21%,70%{opacity:0}100%{transform:translateX(40px);opacity:1}}
@keyframes quake{0%,19%,28%,100%{transform:translate(0,0)}20%{transform:translate(-5px,3px)}22%{transform:translate(5px,-3px)}24%{transform:translate(-3px,2px)}26%{transform:translate(2px,-1px)}}
@keyframes score{0%{opacity:1;transform:translateY(0)}70%{opacity:1}100%{opacity:0;transform:translateY(-22px)}}
@keyframes spin{from{transform:scaleX(1)}to{transform:scaleX(.2)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

# Particle burst: eight pixels fly out, then rest for the remainder of the period.
SPARKS = [(18, 0), (13, 13), (0, 18), (-13, 13), (-18, 0), (-13, -13), (0, -18), (13, -13)]
STYLE = STYLE.replace("</style>", "".join(
    f"@keyframes p{i}{{0%{{opacity:1;transform:translate(0,0)}}14%{{opacity:1}}"
    f"22%,100%{{opacity:0;transform:translate({dx}px,{dy}px)}}}}" for i, (dx, dy) in enumerate(SPARKS)) + "</style>")


def burst(x, y, color, delay, period, size=4):
    return "".join(
        rect(x - size // 2, y - size // 2, size, size, color,
             f' opacity="0" style="animation:p{i} {period:.3f}s ease-out {delay:.2f}s infinite"')
        for i in range(len(SPARKS)))


def dropping(x, y, value, size, color, delay):
    """Letters fall into place one by one, then hop in a wave now and then."""
    out = []
    for i, char in enumerate(clean(value)):
        out.append(f'<g class="drop" style="animation-delay:{delay + i * 0.06:.2f}s">'
                   f'<g class="hop" style="animation-delay:{2 + i * 0.08:.2f}s">'
                   + text(x + i * 6 * size, y, char, size, color) + "</g></g>")
    return "".join(out)


def intro(delay, wave=None, name="run"):
    """Appears after `delay` seconds; with `wave`, a light then keeps running across."""
    if wave is None:
        return f' class="in" style="animation-delay:{delay:.2f}s"'
    return f' class="{name}" style="animation-delay:{delay:.2f}s,{wave:.2f}s"'


def space_scene(x, y, w, h):
    """A small looping side-scroller: the ship collects coins while stars pass."""
    rng = random.Random(3)
    out = [f'<clipPath id="sky"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>',
           '<g class="quake">', rect(x - 4, y - 4, w + 8, h + 8, LINE), rect(x, y, w, h, PANEL),
           '<g clip-path="url(#sky)">']
    stars = [(rng.randrange(0, w, 3), rng.randrange(6, h - 8, 3), rng.choice([3, 3, 6]),
              rng.choice([TEXT, DIM, DIM, CYAN]), rng.random() * 2) for _ in range(34)]
    out.append('<g class="stars">')
    for copy in (0, w):  # two copies make the scroll seamless
        for sx, sy, size, color, delay in stars:
            out.append(rect(x + sx + copy, y + sy, size, size, color,
                            f' class="twinkle" style="animation-delay:{delay:.1f}s"'))
    out.append("</g>")
    for i in range(3):
        cx, cy = x + w - 24, y + h // 2 - 8
        out.append(f'<g class="coin" style="animation-delay:{i * 4 / 3:.2f}s"><g class="spin">'
                   + rect(cx + 4, cy, 8, 16, GOLD) + rect(cx, cy + 4, 16, 8, GOLD)
                   + rect(cx + 6, cy + 4, 4, 8, ORANGE) + "</g></g>")
    out.append('<g class="ship">')
    for row, line in enumerate(SHIP.split()):
        for col, key in enumerate(line):
            if key != ".":
                extra = ' class="flame"' if key in "yo" else ""
                out.append(rect(x + 28 + col * 6, y + h // 2 - 27 + row * 6, 6, 6, SHIP_COLORS[key], extra))
    out.append("</g>")
    mid = y + h // 2
    rock_x = x + 262
    out.append('<g class="laser">' + rect(x + 104, mid - 24, 18, 4, RED) + "</g>")
    out.append('<g class="rock">' + rect(rock_x, mid - 32, 18, 20, DIM) + rect(rock_x - 4, mid - 28, 26, 12, DIM)
               + rect(rock_x + 4, mid - 26, 6, 6, LINE) + "</g>")
    for color, delay, size in ((ORANGE, 0.8, 8), (GOLD, 0.88, 5), (TEXT, 0.96, 3)):
        out.append(burst(rock_x + 9, mid - 22, color, delay, 4, size))
    out.append(burst(x + 100, mid, GOLD, 4, 4 / 3))
    out.append('<g class="score" opacity="0" style="animation-delay:4s">'
               + text(x + 104, mid + 24, "+10", 2, GOLD) + "</g>")
    out.append("</g></g>")
    return "".join(out)


def svg(height, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}" shape-rendering="crispEdges" role="img" '
            f'aria-label="{escape(label)}">{STYLE}{body}</svg>\n')


def level_of(xp):
    """Level n starts at 10*(n-1)^2 contributions."""
    level = int(math.sqrt(xp / 10)) + 1
    start, end = 10 * (level - 1) ** 2, 10 * level ** 2
    return level, (xp - start) / (end - start), end


def streaks(days):
    best = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        best = max(best, run)
    current = 0
    # An empty today does not break the streak: the day is not over yet.
    tail = days[:-1] if days and not days[-1][1] else days
    for _, count in reversed(tail):
        if not count:
            break
        current += 1
    return current, best


def hero(data):
    synced = data is not None
    xp = sum(data["years"].values()) if synced else 0
    level, progress, next_xp = level_of(xp)
    current, best = streaks(data["days"]) if synced else (0, 0)
    show = (lambda v: f"{v:,}") if synced else (lambda v: "???")

    body = [window(300, "PLAYER CARD")]
    body.append(text(W - 20, 20, "SYNCED " + data["updated"] if synced else "AWAITING FIRST SYNC",
                     2, DIM, "end"))
    body.append(space_scene(470, 66, 338, 96))
    body.append(dropping(28, 68, CONFIG["name"], 5, TEXT, 0.1))
    body.append(dropping(28, 114, CONFIG["class"], 3, CYAN, 0.5))
    body.append(rect(28 + width(CONFIG["class"], 3) + 8, 132, 15, 4, CYAN, ' class="blink"'))
    body.append(text(28, 146, CONFIG["tagline"], 2, DIM))
    body.append(text(28, 178, "LV " + (str(level) if synced else "??"), 3, GOLD))
    cells = 42
    filled = round(progress * cells) if synced else 0
    for i in range(cells):
        x = 140 + i * 16
        body.append(rect(x, 178, 12, 21, PANEL))
        if i < filled:
            body.append(rect(x, 178, 12, 21, GOLD, intro(0.4 + i * 0.04, 2 + i * 0.05)))
    if filled:
        tip = 140 + (filled - 1) * 16 + 6
        body.append(burst(tip, 188, GOLD, 0.4 + filled * 0.04, 3))
        body.append(burst(tip, 188, TEXT, 0.5 + filled * 0.04, 3, 3))
    body.append(text(W - 28, 206, f"XP {xp:,} / {next_xp:,}" if synced else "XP ???", 2, DIM, "end"))

    stats = [("CONTRIBS", show(xp), GREEN),
             ("REPOS", show(data["repos"] if synced else 0), CYAN),
             ("PRIVATE", show(data["private"] if synced else 0), BLUE),
             ("BEST RUN", show(best) + (" D" if synced else ""), ORANGE),
             ("STREAK", show(current) + (" D" if synced else ""), RED)]
    for i, (label, value, color) in enumerate(stats):
        x = 28 + i * 158
        body.append(rect(x, 232, 152, 52, PANEL))
        body.append(f'<g class="drop" style="animation-delay:{0.6 + i * 0.25:.2f}s">' + text(x + 76, 240, value, 3, color, "middle")
                    + text(x + 76, 266, label, 2, DIM, "middle") + "</g>")
    return svg(300, "".join(body), f"{CONFIG['name']}, {CONFIG['class']}: GitHub player card")


def languages(data):
    items = data["languages"] if data else []
    height = 76 + max(len(items), 1) * 32
    body = [window(height, "SKILL TREE - LANGUAGES")]
    body.append(text(W - 20, 20, "ALL REPOS, PUBLIC + PRIVATE", 2, DIM, "end"))
    if not items:
        body.append(text(W // 2, 70, "AWAITING FIRST SYNC", 2, DIM, "middle"))
    for i, (name, share) in enumerate(items):
        y, color = 62 + i * 32, BARS[i % len(BARS)]
        body.append(text(28, y, name[:18], 2))
        cells = 40
        filled = max(round(share * cells), 1)
        for c in range(cells):
            body.append(rect(260 + c * 12, y - 2, 9, 18, PANEL))
            if c < filled:
                body.append(rect(260 + c * 12, y - 2, 9, 18, color,
                                 intro(i * 0.15 + c * 0.03, 2 + i * 0.2 + c * 0.04)))
        body.append(burst(260 + (filled - 1) * 12 + 5, y + 7, color, i * 0.15 + filled * 0.03, 7))
        body.append(text(W - 28, y, f"{share * 100:.0f}%", 2, color, "end"))
    return svg(height, "".join(body), "Programming languages used across all repositories")


def world_map(data):
    days = data["days"] if data else []
    body = [window(220, "WORLD MAP - LAST 12 MONTHS")]
    body.append(text(W - 20, 20, f"{sum(c for _, c in days):,} CONTRIBUTIONS" if days else "AWAITING FIRST SYNC",
                     2, DIM, "end"))
    if days:
        first = dt.date.fromisoformat(days[0][0])
        offset = (first.weekday() + 1) % 7  # weeks start on Sunday, as on GitHub
        counts = [c for _, c in days]
    else:
        offset, counts = 0, [0] * 371
    ranked = sorted(c for c in counts if c)
    cuts = [ranked[len(ranked) * q // 4] for q in (1, 2, 3)] if ranked else [1, 2, 3]
    left = (W - 53 * 15 + 3) // 2
    for i, count in enumerate(counts):
        slot = i + offset
        level = 0 if not count else 1 + sum(count > cut for cut in cuts)
        week, day = slot // 7, slot % 7
        x, y = left + week * 15, 64 + day * 15
        body.append(rect(x, y, 12, 12, HEAT[0]))
        if level:
            body.append(rect(x, y, 12, 12, HEAT[level],
                             intro(week * 0.03 + day * 0.02, 2 + week * 0.05 + day * 0.03)))
        if level == 4 and slot % 3 == 0:
            body.append(rect(x + 3, y + 3, 3, 3, TEXT,
                             f' class="twinkle" style="animation-delay:{slot % 11 * 0.2:.1f}s"'))
    body.append(text(W - 28, 188, "MORE", 2, DIM, "end"))
    for i, color in enumerate(HEAT):
        body.append(rect(W - 174 + i * 18, 188, 14, 14, color))
    body.append(text(W - 182, 188, "LESS", 2, DIM, "end"))
    return svg(220, "".join(body), "Contribution heat map for the last twelve months")


def history(data):
    years = sorted(data["years"].items())[-8:] if data else []
    body = [window(260, "CAMPAIGN HISTORY - PER YEAR")]
    if not years:
        body.append(text(W // 2, 130, "AWAITING FIRST SYNC", 2, DIM, "middle"))
        return svg(260, "".join(body), "Contributions per year")
    top = max(v for _, v in years) or 1
    slot = (W - 56) // len(years)
    for i, (year, value) in enumerate(years):
        x = 28 + i * slot + slot // 2
        blocks = math.ceil(value / top * 14) if value else 0
        for b in range(blocks):
            body.append(rect(x - 28, 216 - (b + 1) * 10, 56, 8, BARS[i % len(BARS)],
                             f' class="drop" style="animation-delay:{i * 0.2 + b * 0.09:.2f}s"'))
        body.append(f'<g{intro(i * 0.2 + blocks * 0.08)}>'
                    + text(x, 216 - blocks * 10 - 22, f"{value:,}", 2, TEXT, "middle") + "</g>")
        if value == top:
            for n, (dx, color) in enumerate(((-62, GOLD), (62, CYAN), (-46, GREEN))):
                body.append(burst(x + dx, 90 + n * 22, color, 2 + n * 0.7, 3.5))
        body.append(rect(x - 34, 218, 68, 4, LINE))
        body.append(text(x, 232, year, 2, DIM, "middle"))
    return svg(260, "".join(body), "Contributions per year")


def quests(items):
    height = 62 + len(items) * 40
    body = [window(height, "QUEST LOG - PRIVATE PROJECTS")]
    body.append(text(W - 20, 20, "SOURCE CODE SEALED", 2, DIM, "end"))
    for i, quest in enumerate(items):
        y = 56 + i * 40
        color = BARS[i % len(BARS)]
        body.append(f'<g class="drop" style="animation-delay:{i * 0.18:.2f}s">')
        body.append(rect(28, y, W - 56, 32, PANEL))
        body.append(rect(28, y, 6, 32, color))
        body.append(text(48, y + 9, quest["title"][:40], 2))
        body.append(text(W - 44, y + 9, quest.get("tags", "")[:20], 2, CYAN, "end"))
        body.append("</g>")
    return svg(height, "".join(body), "Private projects, described without names or source code")


def button(label, color):
    """A pixel button. It is a separate image because only whole images can be links on GitHub."""
    w, h = width(label, 2) + 62, 40
    body = [rect(4, 0, w - 8, h - 4, color), rect(0, 4, w, h - 12, color),
            rect(4, h - 4, w - 8, 4, LINE), rect(4, 4, w - 8, h - 12, PANEL)]
    for i in range(4):  # play triangle
        body.append(rect(16 + i * 3, 11 + i * 2, 3, 14 - i * 4, color))
    body.append(f'<g class="hop">{text(40, 11, label, 2, TEXT)}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{escape(label)}">{STYLE}{"".join(body)}</svg>\n')


def link_buttons(items):
    """(file name, label, url) for every project that has a store link."""
    return [(f"play-{re.sub(r'[^a-z0-9]+', '-', q['button'].lower()).strip('-')}", q["button"], q["link"])
            for q in items if q.get("link")]


def graphql(token, query, variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-cards"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"GitHub API returned HTTP {error.code}. Check the PROFILE_TOKEN secret.")
    if payload.get("errors"):
        # Error messages can quote repository names, so only the error types are shown.
        kinds = sorted({e.get("type", "UNKNOWN") for e in payload["errors"]})
        sys.exit(f"GitHub API error: {', '.join(kinds)}")
    return payload["data"]


def fetch(token):
    login = CONFIG["login"]
    viewer = graphql(token, "query{viewer{login}}", {})["viewer"]["login"]
    if viewer.lower() != login.lower():
        sys.exit("PROFILE_TOKEN belongs to a different account than config/profile.json.")

    repos, cursor = [], None
    while True:
        page = graphql(token, """
          query($cursor:String){viewer{repositories(first:50, after:$cursor, ownerAffiliations:OWNER, isFork:false){
            pageInfo{hasNextPage endCursor}
            nodes{isPrivate languages(first:20){edges{size node{name}}}}}}}""", {"cursor": cursor})
        connection = page["viewer"]["repositories"]
        repos += connection["nodes"]
        if not connection["pageInfo"]["hasNextPage"]:
            break
        cursor = connection["pageInfo"]["endCursor"]

    # Every repository weighs the same, so one asset-heavy project cannot drown the rest.
    hidden = set(CONFIG["hidden_languages"])
    shares = {}
    for repo in repos:
        edges = [e for e in repo["languages"]["edges"] if e["node"]["name"] not in hidden]
        size = sum(e["size"] for e in edges)
        for edge in edges:
            shares[edge["node"]["name"]] = shares.get(edge["node"]["name"], 0) + edge["size"] / size
    total = sum(shares.values()) or 1
    top = sorted(shares.items(), key=lambda item: -item[1])[:6]

    created = graphql(token, "query($l:String!){user(login:$l){createdAt}}", {"l": login})["user"]["createdAt"]
    today = dt.datetime.now(dt.timezone.utc).date()
    calendar = """
      query($l:String!,$from:DateTime!,$to:DateTime!){user(login:$l){contributionsCollection(from:$from,to:$to){
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

    def period(start, end):
        result = graphql(token, calendar, {"l": login, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"})
        return result["user"]["contributionsCollection"]["contributionCalendar"]

    years, all_days = {}, {}
    for year in range(int(created[:4]), today.year + 1):
        data = period(dt.date(year, 1, 1), min(dt.date(year, 12, 31), today))
        years[str(year)] = data["totalContributions"]
        for week in data["weeks"]:
            for day in week["contributionDays"]:
                all_days[day["date"]] = day["contributionCount"]

    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    days = [(d.isoformat(), all_days.get(d.isoformat(), 0))
            for d in (start + dt.timedelta(n) for n in range((today - start).days + 1))]

    return {"repos": len(repos), "private": sum(r["isPrivate"] for r in repos),
            "languages": [(name, value / total) for name, value in top],
            "years": years, "days": days, "updated": today.isoformat()}


def demo():
    rng = random.Random(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    days = [((start + dt.timedelta(n)).isoformat(), rng.choice([0, 0, 0, 1, 2, 4, 7, 12]))
            for n in range((today - start).days + 1)]
    return {"repos": 42, "private": 31, "updated": today.isoformat(), "days": days,
            "years": {"2022": 60, "2023": 310, "2024": 720, "2025": 1180, "2026": 1650},
            "languages": [("C#", .52), ("Java", .18), ("JavaScript", .13), ("Python", .11), ("HTML", .06)]}


def readme(items, folder):
    cards = [("hero", "Player card"), ("quests", "Quest log: private projects"),
             ("languages", "Languages"), ("map", "Contributions, last 12 months"),
             ("history", "Contributions per year")]
    lines = ['<div align="center">', ""]
    for name, alt in cards:
        if name == "quests" and not items:
            continue
        lines.append(f'<img src="{folder}/{name}.svg" width="100%" alt="{alt}">')
        if name == "quests" and link_buttons(items):
            links = [f'<a href="{escape(url)}"><img src="{folder}/{file}.svg" height="40" alt="{escape(label)}"></a>'
                     for file, label, url in link_buttons(items)]
            lines += ["", "<p>" + "&nbsp;&nbsp;".join(links) + "</p>", ""]
    lines += ["", "<sub>Most of my work lives in private repositories. These cards show totals only "
              "and refresh daily.</sub>", "", "</div>", ""]
    return "\n".join(lines)


def cards_for(data, items):
    cards = {"hero": hero(data), "languages": languages(data), "map": world_map(data), "history": history(data)}
    if items:
        cards["quests"] = quests(items)
    return cards


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--demo":
        data, out = demo(), ROOT / "preview"
    elif mode == "--empty":
        data, out = None, ROOT / "assets"
    else:
        token = os.environ.get("PROFILE_TOKEN")
        if not token:
            sys.exit("PROFILE_TOKEN is not set. See KURULUM.md.")
        data, out = fetch(token), ROOT / "assets"

    out.mkdir(exist_ok=True)
    items = CONFIG["quests"]
    draft = ROOT / "preview" / "quests_draft.json"
    if mode == "--demo" and draft.exists():
        items = json.loads(draft.read_text(encoding="utf-8"))
    if mode == "--demo" and not items:
        items = [{"title": "Example: mobile puzzle game", "text": "Level system, save data and ad integration",
                  "tags": "Unity - C# - Android"},
                 {"title": "Example: playable ad series", "text": "Small HTML5 ads built for mobile networks",
                  "tags": "JavaScript - HTML5"}]
    cards = cards_for(data, items)
    if not items:
        (out / "quests.svg").unlink(missing_ok=True)
    for old in out.glob("play-*.svg"):
        old.unlink()
    for i, (file, label, _) in enumerate(link_buttons(items)):
        cards[file] = button(label, (GREEN, CYAN, GOLD)[i % 3])
    for name, content in cards.items():
        (out / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")

    if mode == "--demo":
        page = readme(items, ".").replace('width="100%"', 'width="840" style="display:block;margin:8px auto"')
        (out / "index.html").write_text(
            f'<!doctype html><meta charset="utf-8"><title>Preview (demo data)</title>'
            f'<body style="background:#010409;color:#8b949e;font-family:sans-serif">{page}',
            encoding="utf-8")
    else:
        (ROOT / "README.md").write_text(readme(items, "assets"), encoding="utf-8", newline="\n")
    print(f"Wrote {len(cards)} cards to {out.name}/")


if __name__ == "__main__":
    main()
