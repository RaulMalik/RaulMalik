"""Draws the README's picture: my GitHub contribution calendar as a piece of phulkari, the darned silk
embroidery of Punjab, with a needle parked at today.

    python hero/render.py calendar.json [auto|morning|afternoon|evening|night] out/

Writes out/phulkari-light.svg and out/phulkari-dark.svg and prints the part of the day it drew. The standard
library only, so the workflow installs nothing. The text is drawn from glyph outlines in kit.json (IBM Plex,
OFL), so the pictures load no font.
"""
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
KIT = json.loads((HERE / "kit.json").read_text())
TZ = ZoneInfo("Europe/Copenhagen")

NAME = "Raul Malik"
HELLO = "Hi, I’m Raul."
TAGLINE = "I build fast, dependable systems from the metal up, stitch by stitch."
PLACE = "Copenhagen"

W = 846  # the README column at its widest
PITCH = 14.6  # one day's square
SITE = "raulmalik.com"
SIG_W = 214  # the sewn signature's width

THEMES = {
    "light": {
        "page": "#ffffff", "ink": "#1f2328", "muted": "#59636e", "trace": "#d5dae0",
        # on white the quiet days are pale silk and the busiest are madder red with a gold heart
        "silk": ["#f0cd88", "#f2a636", "#e5791a", "#a8282a"], "accent": "#f5bd2f",
        "thread": "#8e2a22", "needle": "#c9ced5", "needle_edge": "#6e747c",
    },
    "dark": {
        "page": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1", "trace": "#2a313c",
        "silk": ["#cfc3a4", "#e8891a", "#eeb12c", "#ffd25a"], "accent": "#e0559a",
        "thread": "#eeb12c", "needle": "#c3c8d0", "needle_edge": "#5d636c",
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


def levels(days):
    """0 for a bare day, else 1 to 4 on a log scale against the busy end of the year (its 97th percentile),
    so one huge day does not leave the rest of the year pale."""
    counts = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    if not counts:
        return {}
    top = max(counts[min(len(counts) - 1, int(0.97 * len(counts)))], 2)
    out = {}
    for d in days:
        c = d["contributionCount"]
        if not c:
            out[d["date"]] = 0
            continue
        s = math.log(c) / math.log(top)
        out[d["date"]] = 1 if s < 0.2 else 2 if s < 0.45 else 3 if s < 0.7 else 4
    return out


# --- the cloth --------------------------------------------------------------------------------------------------


def diamond(cx, cy, r, vertical, gap=1.5):
    """Darning stitches filling a diamond: parallel floats, as phulkari is worked from the back of the cloth.
    Neighbouring squares turn their stitches, so the same silk catches the light two ways."""
    out, t = [], -r + gap / 2
    while t < r:
        half = r - abs(t) - 0.35
        if half > 0.45:
            if vertical:
                out.append(f"M{cx + t:.1f} {cy - half:.1f}v{2 * half:.1f}")
            else:
                out.append(f"M{cx - half:.1f} {cy + t:.1f}h{2 * half:.1f}")
        t += gap
    return "".join(out)


def needle(x, y, ang, th, cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<g{c} transform="translate({x:.1f} {y:.1f}) rotate({ang})">'
            f'<path d="M0 0L34 -1.3Q36 0 34 1.3Z" fill="{th["needle"]}" stroke="{th["needle_edge"]}" '
            f'stroke-width=".5"/><path d="M28.5 -.35h4" stroke="{th["needle_edge"]}" stroke-width=".7"/></g>')


def render(cal, days, part, theme_name):
    th = THEMES[theme_name]
    lv = levels(days)
    night = part == "night"
    weeks = cal["weeks"]
    n_weeks = len(weeks)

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

    # the year, stitched straight onto the page
    gy = y + 34
    grid_h = 7 * PITCH

    def centre(wi, wd):
        return wi * PITCH + PITCH / 2, gy + wd * PITCH + PITCH / 2

    radii = {1: 0.34, 2: 0.42, 3: 0.5, 4: 0.5}
    traced, paths, delay = [], [], 0.0
    weights = [0.25 + sum(lv.get(d["date"], 0) for d in w["contributionDays"]) / 7 for w in weeks]
    total = sum(weights)
    for wi, w in enumerate(weeks):
        per = {i: [] for i in range(4)}
        accent = []
        for d in w["contributionDays"]:
            L = lv.get(d["date"], 0)
            cx, cy = centre(wi, d["weekday"])
            if not L:
                r0 = 0.4 * PITCH
                traced.append(f"M{cx:.1f} {cy - r0:.1f}l{r0:.1f} {r0:.1f}l{-r0:.1f} {r0:.1f}l{-r0:.1f} {-r0:.1f}z")
                continue
            vertical = (wi + d["weekday"]) % 2 == 1
            per[L - 1].append(diamond(cx, cy, radii[L] * PITCH, vertical))
            if L == 4:
                accent.append(diamond(cx, cy, 0.2 * PITCH, not vertical, gap=1.5))
        body = "".join(f'<path stroke="url(#silk{i})" d="{"".join(p)}"/>' for i, p in per.items() if p)
        if accent:
            body += f'<path stroke="{th["accent"]}" d="{"".join(accent)}"/>'
        if body:
            paths.append(f"<g>{body}</g>" if night else f'<g class="w" style="animation-delay:{delay:.2f}s">{body}</g>')
        delay += 2.2 * weights[wi] / total
    traced_p = (f'<path stroke="{th["trace"]}" stroke-width=".7" fill="none" stroke-dasharray="1.6 1.4" '
                f'd="{"".join(traced)}"/>')

    # the ground under it: a row of darned triangles, as a phulkari's edge is finished
    base = gy + grid_h + 9
    tri, tri2 = [], []
    step, tw, thh = 13.0, 12.0, 6.5
    for i in range(int(W // step)):
        x = i * step + (W - int(W // step) * step) / 2
        k = 0.6
        while k < tw:
            h = thh * (1 - abs(k - tw / 2) / (tw / 2))
            if h > 0.6:
                (tri if i % 2 == 0 else tri2).append(f"M{x + k:.1f} {base:.1f}v{-h:.1f}")
            k += 1.25
    ground = (f'<path stroke="url(#silk1)" stroke-width="1" d="{"".join(tri)}"/>'
              f'<path stroke="url(#silk2)" stroke-width="1" d="{"".join(tri2)}"/>')

    # the signature, sewn in the same thread, and the words beside it
    sig = KIT["signature"]
    bx0, by0, bx1, by1 = sig["box"]
    s = SIG_W / (bx1 - bx0)
    sig_h = (by1 - by0) * s
    sx, sy = W - SIG_W - 34, base + 14

    def on_sig(px, py):
        return sx + (px - bx0) * s, sy + (py - by0) * s

    sig_start, sig_stop = on_sig(*sig["start"]), on_sig(*sig["stop"])
    sewn = (f'<g mask="url(#sewn)"><path transform="translate({sx - bx0 * s:.2f} {sy - by0 * s:.2f}) scale({s:.5f})" '
            f'd="{sig["d"]}" fill="{th["thread"]}" fill-rule="evenodd" stroke="{th["thread"]}" stroke-width="1.1" '
            f'stroke-dasharray="2.4 .9" vector-effect="non-scaling-stroke"/></g>')
    mask = (f'<mask id="sewn" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="9999">'
            f'<rect{"" if night else " class=\"sew\""} x="{sx - 6:.1f}" y="{sy - 6:.1f}" width="{SIG_W + 12}" '
            f'height="{sig_h + 12:.1f}" fill="#fff"/></mask>')

    ty = base + 34
    start = datetime.fromisoformat(days[0]["date"]).strftime("%b %Y")
    words = [text(SITE, "mono", 16, 0, ty, th["ink"]),
             text(f"since {start} · {PLACE}, ", "mono", 13, 0, ty + 24, th["muted"]),
             text(part, "mono", 13, text_width(f"since {start} · {PLACE}, ", "mono", 13), ty + 24, th["ink"])]

    # one thread through it all: by day it runs from the signature up to the needle, parked where tomorrow's
    # stitch goes; at night the needle lies after the full stop
    last = days[-1]
    nwd = (last["weekday"] + 1) % 7
    nwi = n_weeks if nwd == 0 else n_weeks - 1
    if night:
        # the eye just past the full stop, the point resting back under the signature
        ex, ey = sig_stop[0] + 14, sig_stop[1] + 6
        thread = f"M{sig_stop[0]:.1f} {sig_stop[1]:.1f}C{sig_stop[0] + 2:.1f} {sig_stop[1] + 8:.1f},{ex - 2:.1f} {ey + 4:.1f},{ex:.1f} {ey:.1f}"
        tip = math.radians(-14)
        pin = needle(ex - 34 * math.cos(tip), ey - 34 * math.sin(tip), -14, th)
    else:
        px, py = centre(nwi, nwd)
        ang = -38
        ex, ey = px + 34 * math.cos(math.radians(ang)), py + 34 * math.sin(math.radians(ang))
        # out of the top of the R, round the end of the year (clear of its stitches) and up to the eye
        thread = (f"M{sig_start[0]:.1f} {sig_start[1]:.1f}C{sig_start[0] + 150:.1f} {sig_start[1] - 6:.1f},"
                  f"{W - 4:.1f} {ey + 70:.1f},{ex:.1f} {ey:.1f}")
        pin = needle(px, py, ang, th)
    thread_p = (f'<path class="th" d="{thread}" fill="none" stroke="{th["thread"]}" stroke-width="1" '
                f'stroke-linecap="round" pathLength="1"/>')
    height = math.ceil(max(sy + sig_h, ty + 24) + 12)

    # silk with a sheen that runs across once, after the sewing (never at night)
    grads = []
    for i, c in enumerate(th["silk"]):
        hi = "#fff6dc" if theme_name == "light" else "#fff3c4"
        anim = ("" if night else
                '<animateTransform attributeName="gradientTransform" type="translate" from="-560 0" to="560 0" '
                'begin="3.4s" dur="2.4s" fill="freeze"/>')
        grads.append(
            f'<linearGradient id="silk{i}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="60" '
            f'gradientTransform="translate(-560 0)"><stop offset="0" stop-color="{c}"/>'
            f'<stop offset=".44" stop-color="{c}"/><stop offset=".5" stop-color="{hi}"/>'
            f'<stop offset=".56" stop-color="{c}"/><stop offset="1" stop-color="{c}"/>{anim}</linearGradient>')

    style = "<style>" + ("" if night else
        ".w{opacity:0;animation:st .3s ease-out forwards}@keyframes st{to{opacity:1}}"
        ".sew{transform-box:fill-box;transform-origin:0 0;transform:scaleX(0);"
        "animation:sew 1.1s ease-in-out 2.3s forwards}@keyframes sew{to{transform:scaleX(1)}}"
        ".th{stroke-dasharray:1;stroke-dashoffset:1;animation:dr .7s ease-out 3.4s forwards}"
        "@keyframes dr{to{stroke-dashoffset:0}}"
        "@media (prefers-reduced-motion:reduce){.w{opacity:1;animation:none}.sew{transform:none;animation:none}"
        ".th{stroke-dashoffset:0;animation:none}}") + "</style>"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
        f'role="img" aria-label="{NAME}. {HELLO} {TAGLINE} {SITE}">'
        f"{style}<defs>{''.join(grads)}{mask}</defs>"
        f'<rect width="{W}" height="{height}" fill="{th["page"]}"/>'
        + "".join(head)
        + traced_p
        + f'<g fill="none" stroke-width="1.05">{"".join(paths)}{ground}</g>'
        + sewn
        + thread_p
        + pin
        + "".join(words)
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
        (out / f"phulkari-{name}.svg").write_text(render(cal, days, part, name))
    print(part)


if __name__ == "__main__":
    main(sys.argv)
