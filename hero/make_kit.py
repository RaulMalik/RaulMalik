"""Writes kit.json: the glyph outlines of the README picture's three fonts, so the picture draws its text as
paths and loads no font, and the signature from trace.svg. Run it again only when the fonts or the characters change (needs fontTools):

    pip install fonttools && python hero/make_kit.py
"""
import json
import re
from pathlib import Path

from fontTools.pens.boundsPen import ControlBoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
CHARS = "".join(chr(c) for c in range(32, 127)) + "·’‘“”–—…éøåæÆØÅ"
FONTS = {"sans": "IBMPlexSans-Regular.ttf", "sans-bold": "IBMPlexSans-SemiBold.ttf", "mono": "SourceCodePro-Regular.ttf"}


def outlines(path):
    font = TTFont(path)
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    glyphs = {}
    for ch in CHARS:
        name = cmap.get(ord(ch))
        if name is None:
            continue
        pen = SVGPathPen(gs, lambda v: f"{v:.0f}")
        gs[name].draw(pen)
        glyphs[ch] = [hmtx[name][0], pen.getCommands()]
    return {"upm": font["head"].unitsPerEm, "glyphs": glyphs}


kit = {key: outlines(HERE / "fonts" / name) for key, name in FONTS.items()}
# the signature, from the profile's own trace.svg: its outline, its box, where the pen starts (the top of the R)
# and the full stop, so the picture can sew it and run the thread from it
sig = re.search(r' d="([^"]*)"', (HERE.parent / "trace.svg").read_text()).group(1)
pen = ControlBoundsPen(None)
parse_path(sig, pen)
kit["signature"] = {"d": sig, "box": [round(v, 1) for v in pen.bounds], "start": [752, 377], "stop": [2817, 1130]}
(HERE / "kit.json").write_text(json.dumps(kit, separators=(",", ":"), ensure_ascii=False))
print(f"kit.json: {(HERE / 'kit.json').stat().st_size} bytes")
