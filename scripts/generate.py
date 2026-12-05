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
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config" / "profile.json").read_text(encoding="utf-8"))

W = 840
BG, PANEL, LINE, TEXT, DIM = "#0d1020", "#171b33", "#3b4272", "#f4f1de", "#8b90b8"
GOLD, GREEN, CYAN, PINK, ORANGE, PURPLE = "#ffcd55", "#6ee77a", "#5ad1e6", "#ff6b97", "#ff9f45", "#b28dff"
BARS = [GOLD, CYAN, GREEN, PINK, PURPLE, ORANGE]
HEAT = ["#20254a", "#1f5c46", "#2f9e5b", "#6ee77a", "#d4ff8f"]

# "rpg" is the palette above; the others replace it.
THEMES = {
    "rpg": {},
    "gameboy": {
        "BG": "#9bbc0f", "PANEL": "#8bac0f", "LINE": "#306230", "TEXT": "#0f380f", "DIM": "#306230",
        "GOLD": "#0f380f", "GREEN": "#0f380f", "CYAN": "#1f4d1f", "PINK": "#0f380f", "ORANGE": "#1f4d1f",
        "PURPLE": "#0f380f", "BARS": ["#0f380f", "#306230"],
        "HEAT": ["#8bac0f", "#6f9420", "#4d7a2a", "#306230", "#0f380f"],
        "SPRITE": {"k": "#0f380f", "h": "#306230", "s": "#9bbc0f", "S": "#8bac0f", "e": "#0f380f",
                   "w": "#9bbc0f", "m": "#306230", "c": "#306230", "b": "#0f380f", "p": "#0f380f", "g": "#306230"},
    },
    "neon": {
        "BG": "#0b0221", "PANEL": "#1d0b45", "LINE": "#ff2fd0", "TEXT": "#ffffff", "DIM": "#a78bfa",
        "GOLD": "#ffe600", "GREEN": "#39ff88", "CYAN": "#00f0ff", "PINK": "#ff2fd0", "ORANGE": "#ff8a3d",
        "PURPLE": "#b14bff", "BARS": ["#ff2fd0", "#00f0ff", "#ffe600", "#39ff88", "#b14bff", "#ff8a3d"],
        "HEAT": ["#1d0b45", "#4b1d8f", "#8a2be2", "#ff2fd0", "#00f0ff"],
        "SPRITE": {"k": "#05000f", "h": "#ff2fd0", "c": "#00a8c8", "b": "#3b1a78", "p": "#ffe600", "g": "#ff2fd0"},
    },
}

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

SPRITE = """
....kkkkkkkk....
...khhhhhhhhk...
..khhhhhhhhhhk..
..khhsssssshhk..
.pkhssssssssgkp.
.pkssewsssewskp.
.pkssessssessk..
..kssssmmsssSk..
...kssssssssk...
..kkcccccccckk..
.kccccwccwcccck.
kcckcccccccckcck
kssk.cccccc.kssk
.kk.kbbbbbbk.kk.
....kbbk.kbbk...
...kkkk...kkkk..
"""
SPRITE_COLORS = {"k": "#05060d", "h": "#4a2f22", "s": "#e9b08a", "S": "#c98b68", "e": "#1a1a2e",
                 "w": "#ffffff", "m": "#8a3b3b", "c": "#3f6fd8", "b": "#2b3050", "p": "#ff6b97",
                 "g": "#4a2f22"}


def apply_theme(name):
    if name not in THEMES:
        sys.exit(f"Unknown theme. Choose one of: {', '.join(THEMES)}")
    base = apply_theme.base
    theme = THEMES[name]
    globals().update({key: value for key, value in {**base, **theme}.items() if key != "SPRITE"})
    SPRITE_COLORS.clear()
    SPRITE_COLORS.update({**apply_theme.sprite, **theme.get("SPRITE", {})})


apply_theme.base = {key: globals()[key] for key in (
    "BG", "PANEL", "LINE", "TEXT", "DIM", "GOLD", "GREEN", "CYAN", "PINK", "ORANGE", "PURPLE", "BARS", "HEAT")}
apply_theme.sprite = dict(SPRITE_COLORS)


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


def svg(height, body, label):
    style = ("<style>.bob{animation:bob 1.2s steps(2,end) infinite}"
             ".blink{animation:blink 1s steps(2,start) infinite}"
             "@keyframes bob{50%{transform:translateY(4px)}}"
             "@keyframes blink{to{visibility:hidden}}"
             "@media (prefers-reduced-motion:reduce){.bob,.blink{animation:none}}</style>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}" shape-rendering="crispEdges" role="img" '
            f'aria-label="{escape(label)}">{style}{body}</svg>\n')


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
    body.append(rect(28, 64, 144, 152, PANEL))
    body.append('<g class="bob">')
    for row, line in enumerate(SPRITE.split()):
        for col, key in enumerate(line):
            if key != ".":
                body.append(rect(36 + col * 8, 72 + row * 8, 8, 8, SPRITE_COLORS[key]))
    body.append("</g>")
    body.append(rect(44, 204, 112, 4, LINE))

    body.append(text(196, 68, CONFIG["name"], 5))
    body.append(text(196, 114, CONFIG["class"], 3, CYAN))
    body.append(text(196, 146, CONFIG["tagline"], 2, DIM))
    body.append(text(196, 178, "LV " + (str(level) if synced else "??"), 3, GOLD))
    cells = 30
    filled = round(progress * cells) if synced else 0
    for i in range(cells):
        body.append(rect(316 + i * 16, 178, 12, 21, GOLD if i < filled else PANEL))
    body.append(text(W - 28, 206, f"XP {xp:,} / {next_xp:,}" if synced else "XP ???", 2, DIM, "end"))

    stats = [("CONTRIBS", show(xp), GREEN),
             ("REPOS", show(data["repos"] if synced else 0), CYAN),
             ("PRIVATE", show(data["private"] if synced else 0), PINK),
             ("BEST RUN", show(best) + (" D" if synced else ""), ORANGE),
             ("STREAK", show(current) + (" D" if synced else ""), PURPLE)]
    for i, (label, value, color) in enumerate(stats):
        x = 28 + i * 158
        body.append(rect(x, 232, 152, 52, PANEL))
        body.append(text(x + 76, 240, value, 3, color, "middle"))
        body.append(text(x + 76, 266, label, 2, DIM, "middle"))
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
            body.append(rect(260 + c * 12, y - 2, 9, 18, color if c < filled else PANEL))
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
        body.append(rect(left + slot // 7 * 15, 64 + slot % 7 * 15, 12, 12, HEAT[level]))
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
            body.append(rect(x - 28, 216 - (b + 1) * 10, 56, 8, BARS[i % len(BARS)]))
        body.append(text(x, 216 - blocks * 10 - 22, f"{value:,}", 2, TEXT, "middle"))
        body.append(rect(x - 34, 218, 68, 4, LINE))
        body.append(text(x, 232, year, 2, DIM, "middle"))
    return svg(260, "".join(body), "Contributions per year")


def quests(items):
    height = 60 + len(items) * 90
    body = [window(height, "QUEST LOG - PRIVATE PROJECTS")]
    body.append(text(W - 20, 20, "SOURCE CODE SEALED", 2, DIM, "end"))
    for i, quest in enumerate(items):
        y = 58 + i * 90
        done = quest.get("status", "").lower() == "completed"
        color = GREEN if done else ORANGE
        body.append(rect(28, y, W - 56, 80, PANEL))
        body.append(rect(28, y, 6, 80, color))
        body.append(text(48, y + 10, quest["title"][:44], 2))
        body.append(text(48, y + 34, quest["text"][:62], 2, DIM))
        body.append(text(48, y + 56, quest.get("tags", "")[:62], 2, CYAN))
        label = "CLEARED" if done else "IN PROGRESS"
        body.append(text(W - 44, y + 10, label, 2, color, "end"))
        if not done:
            body.append(rect(W - 44 - width(label, 2) - 18, y + 14, 8, 8, color, ' class="blink"'))
    return svg(height, "".join(body), "Private projects, described without names or source code")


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


def readme(has_quests, folder):
    cards = [("hero", "Player card"), ("quests", "Quest log: private projects"),
             ("languages", "Languages"), ("map", "Contributions, last 12 months"),
             ("history", "Contributions per year")]
    lines = ['<div align="center">', ""]
    lines += [f'<img src="{folder}/{name}.svg" width="100%" alt="{alt}">'
              for name, alt in cards if has_quests or name != "quests"]
    lines += ["", "<sub>Most of my work lives in private repositories. These cards show totals only "
              "and refresh daily.</sub>", "", "</div>", ""]
    return "\n".join(lines)


def cards_for(data, items):
    cards = {"hero": hero(data), "languages": languages(data), "map": world_map(data), "history": history(data)}
    if items:
        cards["quests"] = quests(items)
    return cards


def gallery(data, items):
    """One self-contained page that shows every theme next to each other."""
    columns = []
    for theme, title in (("rpg", "RPG"), ("gameboy", "Game Boy"), ("neon", "Neon arcade")):
        apply_theme(theme)
        cards = cards_for(data, items)
        order = ("hero", "quests", "languages", "map", "history")
        body = "".join(cards[n].replace(f'width="{W}" height=', 'width="100%" data-h=', 1) for n in order if n in cards)
        columns.append(f"<section><h2>{title}</h2>{body}</section>")
    return ('<!doctype html><meta charset="utf-8"><title>Themes (demo data)</title><style>'
            "body{margin:0;padding:16px;background:#010409;color:#e6edf3;font-family:sans-serif}"
            "main{display:flex;flex-wrap:wrap;gap:16px}section{flex:1 1 380px;min-width:0}"
            "svg{display:block;margin-bottom:8px;height:auto}</style>"
            f"<main>{''.join(columns)}</main>")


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
    if mode == "--demo" and not items:
        items = [{"title": "Example: mobile puzzle game", "text": "Level system, save data and ad integration",
                  "tags": "Unity - C# - Android", "status": "in progress"},
                 {"title": "Example: playable ad series", "text": "Small HTML5 ads built for mobile networks",
                  "tags": "JavaScript - HTML5", "status": "completed"}]
    if mode == "--demo":
        (out / "themes.html").write_text(gallery(data, items), encoding="utf-8")
    apply_theme(CONFIG.get("theme", "rpg"))
    cards = cards_for(data, items)
    if not items:
        (out / "quests.svg").unlink(missing_ok=True)
    for name, content in cards.items():
        (out / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")

    if mode == "--demo":
        page = readme(bool(items), ".").replace('width="100%"', 'width="840" style="display:block;margin:8px auto"')
        (out / "index.html").write_text(
            f'<!doctype html><meta charset="utf-8"><title>Preview (demo data)</title>'
            f'<body style="background:#010409;color:#8b949e;font-family:sans-serif">{page}',
            encoding="utf-8")
    else:
        (ROOT / "README.md").write_text(readme(bool(items), "assets"), encoding="utf-8", newline="\n")
    print(f"Wrote {len(cards)} cards to {out.name}/")


if __name__ == "__main__":
    main()
