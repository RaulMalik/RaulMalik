"""Draws the README's picture: my GitHub contribution calendar as a Punjabi field through the year, a clump of
crops a week, with a kite flying from today.

    python hero/render.py calendar.json [auto|morning|afternoon|evening|night] out/

Writes out/punjab-light.svg and out/punjab-dark.svg and prints the part of the day it drew. The standard library
only, so the workflow installs nothing. The text is drawn from glyph outlines in kit.json (IBM Plex, OFL), so the
pictures load no font.
"""
import hashlib
import json
import math
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
KIT = json.loads((HERE / "kit.json").read_text())
TZ = ZoneInfo("Europe/Copenhagen")

NAME = "Raul Malik"
HELLO = "Hi, I’m Raul."
TAGLINE = "I build fast, dependable systems from the metal up, season by season."
PLACE = "Copenhagen"

W = 846  # the README column at its widest
PITCH = 14.6  # one week's strip of field
CROP_H = 92  # the tallest clump, for the busiest weeks
SITE = "raulmalik.com"
SIG_W = 150

THEMES = {
    "light": {
        "page": "#ffffff", "ink": "#1f2328", "muted": "#59636e",
        "stem": "#5d8a2f", "young": "#86b244", "ripe": "#d4a017", "straw": "#c39a3c",
        "mustard": "#f0c419", "paddy": "#4d9a3b", "rice": "#c9962c",
        "soil": "#8b5e3c", "furrow": "#b8906c", "moon": "#c9cdd3",
        "kite": "#c8283f", "kite2": "#f2b705", "spar": "#6b3a1e", "string": "#8a8f97", "spool": "#9a6a3c",
    },
    "dark": {
        "page": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1",
        "stem": "#6aa53c", "young": "#94c150", "ripe": "#e6b532", "straw": "#cfa448",
        "mustard": "#ffd31f", "paddy": "#5cb04a", "rice": "#d9a73a",
        "soil": "#6e4a30", "furrow": "#8f6a4c", "moon": "#f1e7c4",
        "kite": "#e0405a", "kite2": "#ffc81a", "spar": "#4a2a14", "string": "#8b929b", "spool": "#b07c46",
    },
}

def part_of_day(now):
    h = now.hour
    if 6 <= h < 12:
        return "morning"
    if 12 <= h < 17:
        return "afternoon"
    if 17 <= h < 23:
        return "evening"
    return "night"


# --- text as outlines -------------------------------------------------------------------------------------------


def text_width(s, font, size):
    f = KIT[font]
    return sum(f["glyphs"].get(ch, f["glyphs"]["?"])[0] for ch in s) * size / f["upm"]


def text(s, font, size, x, y, fill, anchor="start"):
    f = KIT[font]
    scale = size / f["upm"]
    if anchor == "end":
        x -= text_width(s, font, size)
    parts, pen = [], 0
    for ch in s:
        adv, d = f["glyphs"].get(ch, f["glyphs"]["?"])
        if d:
            parts.append(f'<path transform="translate({pen} 0)" d="{d}"/>')
        pen += adv
    return (f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({scale:.5f} {-scale:.5f})">'
            + "".join(parts) + "</g>")


def wrap(words, font, size, width, first_indent=0.0):
    lines, cur, indent = [], "", first_indent
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and indent + text_width(trial, font, size) > width:
            lines.append(cur)
            cur, indent = w, 0.0
        else:
            cur = trial
    lines.append(cur)
    return lines


# --- the calendar -----------------------------------------------------------------------------------------------


def load(path):
    cal = json.loads(Path(path).read_text())["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    if not days:
        raise SystemExit("render: the calendar holds no days")
    if sum(d["contributionCount"] for d in days) != cal["totalContributions"]:
        raise SystemExit("render: the days do not add up to the calendar's total")
    return cal, days


def week_levels(weeks):
    """Each week's height, from 0 to 1: the square root of its contributions against the busy end of the year (the
    97th percentile of weeks with any), so one huge week does not flatten the rest."""
    totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    busy = sorted(t for t in totals if t)
    if not busy:
        return [0.0] * len(totals)
    top = busy[min(len(busy) - 1, int(0.97 * len(busy)))]
    return [math.sqrt(min(t, top) / top) if t else 0.0 for t in totals]


def season(day):
    """What grows in a Punjabi field in that month: mustard (sarson) in the winter, wheat (the rabi crop) green
    into spring and ripe by Vaisakhi in April, then rice (the kharif crop) green through the monsoon and golden at
    harvest."""
    m = day.month
    if m in (12, 1):
        return "mustard"
    if m in (2, 3):
        return "wheat"
    if m in (4, 5):
        return "ripe"
    if m in (6, 7, 8):
        return "paddy"
    return "rice"


def jitter(key, i):
    """A number in [0, 1) fixed by the week's date, so a clump keeps its shape as the year moves on."""
    return hashlib.sha256(f"{key}/{i}".encode()).digest()[0] / 256


# --- pixel art --------------------------------------------------------------------------------------------------

PX = 3  # one pixel of the field, in the picture's units


class Sprite:
    """A set of pixels, each a colour, drawn as merged runs so the picture stays small."""

    def __init__(self):
        self.cells = {}

    def put(self, i, j, colour):
        self.cells[(int(i), int(j))] = colour

    def at(self, x, y, colour):  # a point in picture units, snapped to its pixel
        self.put(math.floor(x / PX), math.floor(y / PX), colour)

    def curve(self, x0, y0, cx, cy, x1, y1, colour):
        steps = max(4, int(math.hypot(x1 - x0, y1 - y0) / PX * 2))
        for k in range(steps + 1):
            t = k / steps
            self.at((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
                    (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1, colour)

    def svg(self, attrs=""):
        rows = {}
        for (i, j), c in self.cells.items():
            rows.setdefault((j, c), []).append(i)
        paths = {}
        for (j, c), xs in rows.items():
            xs.sort()
            run = [xs[0], xs[0]]
            for x in xs[1:] + [None]:
                if x is not None and x == run[1] + 1:
                    run[1] = x
                    continue
                paths.setdefault(c, []).append(f"M{run[0] * PX} {j * PX}h{(run[1] - run[0] + 1) * PX}v{PX}h{-(run[1] - run[0] + 1) * PX}z")
                if x is not None:
                    run = [x, x]
        body = "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in paths.items())
        return f"<g{attrs}>{body}</g>" if body else ""


def clump(sp, x0, ground, h, kind, key, th):
    """One week's crops, drawn into the sprite: three stalks and the head of the crop of its month."""
    gj = math.floor(ground / PX)  # the first row of soil
    if h <= 0:  # a week with none: bare soil with a sprout or two
        for i in range(2):
            if jitter(key, i) > 0.35:
                sp.at(x0 + PITCH * (0.25 + 0.5 * i), ground - 1, th["young"])
        return
    for i in range(3):
        x = x0 + PITCH * (0.18 + 0.32 * i) + (jitter(key, i) - 0.5) * 2
        sh = h * (0.72 + 0.28 * jitter(key, i + 10))
        lean = (jitter(key, i + 20) - 0.5) * 6
        tx, ty = x + lean, ground - sh
        ti, tj = math.floor(tx / PX), math.floor(ty / PX)
        if kind == "paddy":  # rice in the monsoon: a fan of blades
            for b in (-1, 1):
                sp.curve(x, ground - 1, x + b * 1.5, ground - sh * 0.6, tx + b * 4, ty + sh * 0.2, th["paddy"])
            sp.curve(x, ground - 1, x, ground - sh * 0.5, tx, ty, th["paddy"])
            continue
        stem = th["straw"] if kind in ("ripe", "rice") else th["stem"]
        sp.curve(x, ground - 1, x + lean * 0.2, ground - sh * 0.5, tx, ty, stem)
        if sh > 18:  # a leaf
            side = 1 if jitter(key, i + 30) > 0.5 else -1
            lj = math.floor((ground - sh * 0.4) / PX)
            li = math.floor((x + lean * 0.15) / PX)
            sp.put(li + side, lj - 1, stem)
            sp.put(li + 2 * side, lj - 2, stem)
        if kind in ("wheat", "ripe"):  # an ear: a column of grains with grains either side
            c = th["young"] if kind == "wheat" else th["ripe"]
            for k in range(4):
                sp.put(ti, tj + k, c)
                sp.put(ti + (-1 if k % 2 else 1), tj + k, c)
            if kind == "ripe":  # awns
                sp.put(ti - 1, tj - 1, c)
                sp.put(ti + 1, tj - 1, c)
        elif kind == "mustard":  # sarson: a small cross of yellow flowers
            c = th["mustard"]
            for di, dj in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                sp.put(ti + di, tj + dj, c)
        elif kind == "rice":  # a ripe panicle hanging over
            d = 1 if lean >= 0 else -1
            for k, (di, dj) in enumerate(((1, 0), (2, 1), (2, 2), (3, 3))):
                sp.put(ti + d * di, tj + dj, th["rice"])
    del gj


def kite_sprite(sp, ci, cj, th, lying=False):
    """A patang around pixel (ci, cj): a diamond, half crimson and half gold, with its spine, bow and tail."""
    a, t, b = 6, 7, 7
    for di in range(-a, a + 1):
        for dj in range(-t, b + 1):
            u, v = (dj, di) if lying else (di, dj)
            reach = t if v < 0 else b
            if abs(u) / (a + 0.5) + abs(v) / (reach + 0.5) <= 1:
                sp.put(ci + di, cj + dj, th["kite"] if u < 0 else th["kite2"])
    for k in range(-t, b + 1):  # the spine
        sp.put(ci + (k if lying else 0), cj + (0 if lying else k), th["spar"])
    for k in range(-a + 1, a):  # the bow, arched over the top half
        off = -t // 2 + (abs(k) * abs(k)) // 8
        sp.put(ci + (off if lying else k), cj + (k if lying else off), th["spar"])
    for dj, w in ((b + 1, 0), (b + 2, 1)):  # the tail
        for di in range(-w, w + 1):
            sp.put(ci + (dj if lying else di), cj + (di if lying else dj), th["kite"])


def charkhi_sprite(sp, ci, gj, th):
    """The spool the string is wound on, standing in the soil at today."""
    for k in range(1, 5):
        sp.put(ci - 2, gj - k, th["spar"])
        sp.put(ci + 2, gj - k, th["spar"])
    for di in (-1, 0, 1):
        for dj in (2, 3):
            sp.put(ci + di, gj - dj, th["spool"])


def moon_sprite(sp, ci, cj, th):
    for di in range(-4, 5):
        for dj in range(-4, 5):
            if di * di + dj * dj <= 17 and (di - 2) ** 2 + (dj + 1) ** 2 > 12:
                sp.put(ci + di, cj + dj, th["moon"])


def render(cal, days, part, theme_name):
    th = THEMES[theme_name]
    night = part == "night"
    weeks = cal["weeks"]

    # the words, as the picture's own first lines
    y = 34
    head = [text(NAME, "sans-bold", 26, 0, y, th["ink"])]
    size, lead = 36, 46
    y += 58
    hello_w = text_width(HELLO + " ", "sans", size)
    lines = wrap(TAGLINE.split(), "sans", size, W - 10, first_indent=hello_w)
    head.append(text(HELLO, "sans", size, 0, y, th["ink"]))
    head.append(text(lines[0], "sans", size, hello_w, y, th["muted"]))
    for ln in lines[1:]:
        y += lead
        head.append(text(ln, "sans", size, 0, y, th["muted"]))

    # the field, a clump a week, each the crop of its month, in pixels
    ground = math.floor((y + 30 + CROP_H) / PX) * PX
    gj = ground // PX
    lv = week_levels(weeks)
    groups = []
    for wi, w in enumerate(weeks):
        mid = w["contributionDays"][len(w["contributionDays"]) // 2]["date"]
        h = 10 + (CROP_H - 10) * lv[wi] if lv[wi] else 0
        sp = Sprite()
        clump(sp, wi * PITCH, ground, h, season(date.fromisoformat(mid)), mid, th)
        groups.append(sp.svg("" if night else f' class="g" style="animation-delay:{wi * 0.03:.2f}s"'))

    # the soil: two rows of pixels, the top one ploughed in furrows
    soil = Sprite()
    for i in range(W // PX):
        soil.put(i, gj, th["furrow"] if i % 4 == 1 else th["soil"])
        soil.put(i, gj + 1, th["soil"])

    # the kite: its string runs from the spool at today up into the sky; at night it is reeled in and lies in
    # the field under the moon
    ci = math.floor((len(weeks) * PITCH + 12) / PX)
    rig = Sprite()
    charkhi_sprite(rig, ci, gj, th)
    sky, line = "", ""
    if night:
        moon = Sprite()
        moon_sprite(moon, (W - 30) // PX, (ground - CROP_H - 26) // PX, th)
        sky = moon.svg()
        kite_sprite(rig, ci + 9, gj - 5, th, lying=True)
        for k in range(1, 4):
            rig.put(ci + 1 + k, gj - 3 + (k % 2), th["string"])
    else:
        ki, kj = (W - 150) // PX, (ground - CROP_H - 44) // PX
        kite_sprite(rig, ki, kj, th)
        # the string, paid out a few pixels at a time from the spool to the kite's knot
        x0, y0, x1, y1 = ci * PX + 1, ground - 3 * PX, ki * PX + 1, (kj + 1) * PX
        cells, seen = [], set()
        steps = int(math.hypot(x1 - x0, y1 - y0) / PX * 2)
        for k in range(steps + 1):
            t = k / steps
            cx, cy = x0 - 18, y1 + 30
            px = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
            py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
            c = (math.floor(px / PX), math.floor(py / PX))
            if c not in seen:
                seen.add(c)
                cells.append(c)
        chunk = max(1, len(cells) // 10)
        for n in range(0, len(cells), chunk):
            seg = Sprite()
            for c in cells[n:n + chunk]:
                seg.put(*c, th["string"])
            line += seg.svg(f' class="st" style="animation-delay:{1.4 + 0.07 * n / chunk:.2f}s"')
    flier = rig.svg("" if night else ' class="fly"')

    # the signature and the words beside it
    sig = KIT["signature"]
    bx0, by0, bx1, by1 = sig["box"]
    s = SIG_W / (bx1 - bx0)
    sig_h = (by1 - by0) * s
    ty = ground + 38
    sx, sy = W - SIG_W - 4, ty + 30 - sig_h
    signed = (f'<path transform="translate({sx - bx0 * s:.2f} {sy - by0 * s:.2f}) scale({s:.5f})" d="{sig["d"]}" '
              f'fill="{th["muted"]}" fill-rule="evenodd"/>')
    start = datetime.fromisoformat(days[0]["date"]).strftime("%b %Y")
    lead_in = f"since {start} · {PLACE}, "
    words = [text(SITE, "mono", 16, 0, ty, th["ink"]),
             text(lead_in, "mono", 13, 0, ty + 24, th["muted"]),
             text(part, "mono", 13, text_width(lead_in, "mono", 13), ty + 24, th["ink"])]
    height = math.ceil(max(sy + sig_h, ty + 24) + 12)

    style = "<style>.px{shape-rendering:crispEdges}" + ("" if night else
        # the crops grow in a few pixel steps, the string pays out, then the kite is up; all still by ~2.5 s
        ".g{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0);"
        "animation:gr .6s steps(5,end) forwards}@keyframes gr{to{transform:scaleY(1)}}"
        ".st,.fly{opacity:0;animation:on .01s linear forwards}"
        ".fly{animation-delay:2.15s}@keyframes on{to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.g,.st,.fly{animation:none;transform:none;opacity:1}}") + "</style>"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
        f'role="img" aria-label="{NAME}. {HELLO} {TAGLINE} {SITE}">{style}'
        f'<rect width="{W}" height="{height}" fill="{th["page"]}"/>'
        + "".join(head)
        + f'<g class="px">{sky}{"".join(groups)}{soil.svg()}{line}{flier}</g>'
        + signed + "".join(words)
        + "</svg>"
    )


def main(argv):
    if len(argv) != 4:
        raise SystemExit(__doc__)
    cal, days = load(argv[1])
    part = argv[2]
    if part == "auto":
        part = part_of_day(datetime.now(TZ))
    out = Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for name in THEMES:
        (out / f"punjab-{name}.svg").write_text(render(cal, days, part, name))
    print(part)


if __name__ == "__main__":
    main(sys.argv)
