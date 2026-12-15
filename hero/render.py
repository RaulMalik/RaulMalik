"""Draws the README's picture: my GitHub contribution calendar as a Punjabi field through the year, a clump of
crops a week, with a kite flying from today.

    python hero/render.py calendar.json [auto|morning|afternoon|evening|night] out/

Writes out/punjab-light.svg and out/punjab-dark.svg and prints the part of the day it drew. The standard library
only, so the workflow installs nothing. The text is drawn from glyph outlines in kit.json (IBM Plex Sans and Source Code Pro, OFL), so the
pictures load no font.
"""
import hashlib
import json
import os
import re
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
LANGS = "Python · C++ · Rust"
# Simple Icons (CC0): python, cplusplus, rust, drawn in the field's muted ink
ICONS = [(n, re.search(r' d="([^"]+)"', (HERE / "icons" / f"{f}.svg").read_text()).group(1))
         for n, f in [("Python", "python"), ("C++", "cplusplus"), ("Rust", "rust")]]
LANG_STYLE = os.environ.get("LANG_STYLE", "icons")
SIG_W = 118

THEMES = {
    # one ink for the field and one gold, the gold of raulmalik.com, for what is in flower or ripe
    "light": {
        "page": "#ffffff", "ink": "#1f2328", "muted": "#59636e",
        "stem": "#9aa1a9", "young": "#9aa1a9", "ripe": "#b08d57", "straw": "#b9a27c",
        "mustard": "#b08d57", "paddy": "#9aa1a9", "rice": "#b08d57",
        "soil": "#d1d9e0", "moon": "#b08d57",
        "kite": "#ffffff", "kite2": "#b08d57", "spar": "#59636e", "string": "#9aa1a9", "spool": "#59636e",
    },
    "dark": {
        "page": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1",
        "stem": "#5c646d", "young": "#5c646d", "ripe": "#c8a96e", "straw": "#8a7a5c",
        "mustard": "#c8a96e", "paddy": "#5c646d", "rice": "#c8a96e",
        "soil": "#3d444d", "moon": "#c8a96e",
        "kite": "#0d1117", "kite2": "#c8a96e", "spar": "#9198a1", "string": "#5c646d", "spool": "#9198a1",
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


def circle(cx, cy, r):
    return f"M{cx - r:.1f} {cy:.1f}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0"


def clump(x0, ground, h, kind, key, th):
    """One week's crops as a few paths, keyed by colour."""
    out = {}

    def add(colour, d):
        out.setdefault(colour, []).append(d)

    if h <= 0:  # a week with none: bare soil with a few sprouts just showing
        for i in range(2):
            x = x0 + PITCH * (0.3 + 0.4 * i)
            add(th["young"], f"M{x:.1f} {ground:.1f}l-1 -2.5M{x:.1f} {ground:.1f}l1 -3")
        return out
    n = 4
    for i in range(n):
        x = x0 + PITCH * (0.14 + 0.72 * i / (n - 1)) + (jitter(key, i) - 0.5) * 2
        sh = h * (0.72 + 0.28 * jitter(key, i + 10))
        lean = (jitter(key, i + 20) - 0.5) * 5
        tx, ty = x + lean, ground - sh
        if kind == "paddy":  # rice in the monsoon: a fan of blades, no ear yet
            for b in (-1, 0, 1):
                bx = tx + b * 3.2
                add(th["paddy"], f"M{x:.1f} {ground:.1f}Q{x + b * 1.2:.1f} {ground - sh * 0.6:.1f} {bx:.1f} {ty + abs(b) * sh * 0.18:.1f}")
            continue
        stem = th["straw"] if kind in ("ripe", "rice") else th["stem"]
        add(stem, f"M{x:.1f} {ground:.1f}Q{x + lean * 0.2:.1f} {ground - sh * 0.5:.1f} {tx:.1f} {ty:.1f}")
        if sh > 14:  # a leaf off the stalk
            side = 1 if jitter(key, i + 30) > 0.5 else -1
            ly = ground - sh * 0.35
            add(stem, f"M{x + lean * 0.1:.1f} {ly:.1f}q{side * 3:.1f} -3 {side * 6:.1f} -{sh * 0.18:.1f}")
        if kind in ("wheat", "ripe"):  # an ear: spikelets either side of the top, awns on the ripe ones
            colour = th["young"] if kind == "wheat" else th["ripe"]
            for k in range(5):
                yk = ty + 1.2 + k * 2.1
                add(colour, f"M{tx:.1f} {yk:.1f}l-1.7 -2M{tx:.1f} {yk:.1f}l1.7 -2")
            add(colour, f"M{tx:.1f} {ty:.1f}v-2.5")
            if kind == "ripe":
                add(colour, f"M{tx - 1.5:.1f} {ty + 1:.1f}l-1.5 -6M{tx + 1.5:.1f} {ty + 1:.1f}l1.5 -6")
        elif kind == "mustard":  # sarson: a head of small yellow flowers
            for k in range(5):
                a = k * 1.26 + jitter(key, i + 40) * 6
                add(th["mustard"] + "|fill", circle(tx + math.cos(a) * 2.4, ty + math.sin(a) * 2.2, 1.45))
        elif kind == "rice":  # a ripe panicle, heavy, bending over
            d = 1 if lean >= 0 else -1
            for k in range(5):
                add(th["rice"] + "|fill", circle(tx + d * (1.4 + k * 1.3), ty + 1 + k * k * 0.35, 0.95))
    return out


def kite(x, y, ang, th, cls=""):
    """A patang: a diamond of paper in two colours on a bamboo spine, the bow (kamaan) across its top half, and
    a little paper tail."""
    c = f' class="{cls}"' if cls else ""
    a, t, b = 12.5, 14, 15
    return (
        f'<g{c} transform="translate({x:.1f} {y:.1f}) rotate({ang}) scale(1.3)">'
        f'<path d="M0 {-t}L{-a} 0L0 {b}z" fill="{th["kite"]}" stroke="{th["spar"]}" stroke-width=".7" stroke-linejoin="round"/>'
        f'<path d="M0 {-t}L{a} 0L0 {b}z" fill="{th["kite2"]}"/>'
        f'<path d="M0 {b - 1}l-4 6h8z" fill="{th["kite2"]}"/>'
        f'<path d="M0 {-t}V{b}M{-a} 0Q0 {-t * 0.75:.1f} {a} 0" fill="none" stroke="{th["spar"]}" stroke-width=".9"/>'
        "</g>"
    )


def charkhi(x, ground, th):
    """The spool the string is wound on, standing in the soil at today."""
    return (f'<g transform="translate({x:.1f} {ground:.1f})">'
            f'<path d="M-4.5 0v-11M4.5 0v-11" stroke="{th["spar"]}" stroke-width="1.3" stroke-linecap="round"/>'
            f'<rect x="-4" y="-9" width="8" height="6" rx="2" fill="{th["spool"]}"/>'
            f'<path d="M-4 -7.5h8M-4 -5.5h8" stroke="{th["string"]}" stroke-width=".5"/></g>')


def langs(ty, th):
    """The three languages at the right end of the site line: as words, logos with names, or logos alone."""
    if LANG_STYLE == "text":
        return text(LANGS, "mono", 13, W - 4, ty, th["muted"], anchor="end")
    if LANG_STYLE == "icons":
        size, out, x = 18, [], W - 4
        for name, d in reversed(ICONS):
            x -= size
            out.append(f'<path transform="translate({x:.1f} {ty - size + 3:.1f}) scale({size / 24:.4f})" d="{d}" '
                       f'fill="{th["muted"]}"><title>{name}</title></path>')
            x -= 14
        return "".join(out)
    size, gap, out, x = 15, 6, [], W - 4
    for name, d in reversed(ICONS):
        x -= text_width(name, "mono", 13)
        out.append(text(name, "mono", 13, x, ty, th["muted"]))
        x -= gap + size
        out.append(f'<path transform="translate({x:.1f} {ty - size + 2:.1f}) scale({size / 24:.4f})" d="{d}" '
                   f'fill="{th["muted"]}"/>')
        x -= 18
    return "".join(out)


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

    # the field, a clump a week, each the crop of its month
    ground = y + 30 + CROP_H
    lv = week_levels(weeks)
    groups = []
    for wi, w in enumerate(weeks):
        mid = w["contributionDays"][len(w["contributionDays"]) // 2]["date"]
        h = 10 + (CROP_H - 10) * lv[wi] if lv[wi] else 0
        parts = clump(wi * PITCH, ground, h, season(date.fromisoformat(mid)), mid, th)
        body = ""
        for key, ds in parts.items():
            colour, _, fill = key.partition("|")
            if fill:
                body += f'<path fill="{colour}" d="{"".join(ds)}"/>'
            else:
                body += f'<path fill="none" stroke="{colour}" stroke-width="1" stroke-linecap="round" d="{"".join(ds)}"/>'
        cls = "" if night else f' class="g" style="animation-delay:{wi * 0.03:.2f}s"'
        groups.append(f"<g{cls}>{body}</g>")

    # the ground: one hairline
    soil = f'<path d="M0 {ground + .5:.1f}H{W}" stroke="{th["soil"]}" stroke-width="1"/>'

    # the kite: its string runs from the spool at today up into the sky; at night it is reeled in and lies in
    # the field under the moon
    cx = len(weeks) * PITCH + 12
    spool = charkhi(cx, ground, th)
    if night:
        mx, my = W - 34, ground - CROP_H - 26
        sky = f'<path d="M{mx:.1f} {my - 9:.1f}a12 12 0 1 0 0 24a15 15 0 0 1 0 -24z" fill="{th["moon"]}"/>'
        string = f"M{cx:.1f} {ground - 8:.1f}c6 -3 12 2 18 -2"
        flier = kite(cx + 34, ground - 9, 78, th)
    else:
        kx, ky, ang = W - 150, ground - CROP_H - 44, 16
        # the knot where the string is tied, on the spine just below the bow
        a = math.radians(ang)
        lx, ly = 0, 4 * 1.3
        bx, by = kx + lx * math.cos(a) - ly * math.sin(a), ky + lx * math.sin(a) + ly * math.cos(a)
        sky = ""
        string = f"M{cx:.1f} {ground - 8:.1f}Q{cx - 18:.1f} {by + 12:.1f} {bx:.1f} {by:.1f}"
        flier = (f'<g class="fly" style="transform-origin:{bx:.1f}px {by:.1f}px">'
                 f'{kite(kx, ky, ang, th)}</g>')
    line = (f'<path class="str" d="{string}" fill="none" stroke="{th["string"]}" stroke-width=".8" '
            f'pathLength="1"/>')
    rig = line + spool + flier

    # the signature and the words beside it
    sig = KIT["signature"]
    bx0, by0, bx1, by1 = sig["box"]
    s = SIG_W / (bx1 - bx0)
    sig_h = (by1 - by0) * s
    ty = ground + 38
    sx, sy = W - SIG_W - 4, 6
    signed = (f'<path transform="translate({sx - bx0 * s:.2f} {sy - by0 * s:.2f}) scale({s:.5f})" d="{sig["d"]}" '
              f'fill="{th["muted"]}" fill-rule="evenodd"/>')
    start = datetime.fromisoformat(days[0]["date"]).strftime("%b %Y")
    lead_in = f"since {start} · {PLACE}, "
    words = [text(SITE, "mono", 16, 0, ty, th["ink"]),
             text(lead_in, "mono", 13, 0, ty + 24, th["muted"]),
             text(part, "mono", 13, text_width(lead_in, "mono", 13), ty + 24, th["ink"]),
             langs(ty, th)]
    height = math.ceil(ty + 24 + 12)

    style = "<style>" + ("" if night else
        ".g{transform-box:fill-box;transform-origin:50% 100%;transform:scaleY(0);"
        "animation:gr .7s cubic-bezier(.2,.8,.3,1) forwards}@keyframes gr{to{transform:scaleY(1)}}"
        ".str{stroke-dasharray:1;stroke-dashoffset:1;animation:dr 1.1s ease-out 1.4s forwards}"
        "@keyframes dr{to{stroke-dashoffset:0}}"
        ".fly{transform-box:view-box;opacity:0;"
        "animation:show .4s ease-out 2.2s forwards}"
        "@keyframes show{to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.g,.fly,.str{animation:none;transform:none;"
        "rotate:none;opacity:1;stroke-dashoffset:0}}") + "</style>"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
        f'role="img" aria-label="{NAME}. {HELLO} {TAGLINE} {LANGS}. {SITE}">{style}'
        f'<rect width="{W}" height="{height}" fill="{th["page"]}"/>'
        + "".join(head) + sky + "".join(groups) + soil + rig + signed + "".join(words)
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
