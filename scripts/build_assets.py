#!/usr/bin/env python3
"""Draws the one figure in the profile README: a Turkish word splitting into its parts.

Text is shaped with HarfBuzz and written as SVG paths, so it needs no web font.
Four files come out: light and dark, wide and phone.

  pip install fonttools brotli uharfbuzz
  python scripts/build_assets.py "path/to/BricolageGrotesque[opsz,wdth,wght].ttf"
"""
import io
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "v3"
# GitHub's own text colours, plus one accent for the suffixes
THEMES = {"light": ("#1f2328", "#59636e", "#2448d8"), "dark": ("#e6edf3", "#9198a1", "#8aadff")}
PARTS = (("çöz", "solve"), ("ebil", "can"), ("eceğ", "will"), ("im", "I"))


class Face:
    def __init__(self, key, source, wght, opsz):
        self.key = key
        buf = io.BytesIO()
        instantiateVariableFont(TTFont(source), {"wght": wght, "opsz": opsz, "wdth": 100}).save(buf)
        self.font = TTFont(io.BytesIO(buf.getvalue()))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(buf.getvalue()))

    def shape(self, text):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        hb.shape(self.hb, b, {"kern": True, "liga": False})
        return b.glyph_infos, b.glyph_positions

    def width(self, text, size):
        return sum(p.x_advance for p in self.shape(text)[1]) * size / self.upm

    def draw(self, defs, x, y, text, size):
        x_units, uses = 0, []
        for info, pos in zip(*self.shape(text)):
            gid = f"{self.key}{info.codepoint}"
            if gid not in defs:
                pen = SVGPathPen(self.glyphs)
                self.glyphs[self.order[info.codepoint]].draw(pen)
                defs[gid] = pen.getCommands()
            if defs[gid]:
                uses.append(f'<use href="#{gid}" x="{x_units + pos.x_offset}"/>')
            x_units += pos.x_advance
        k = size / self.upm
        return f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})">{"".join(uses)}</g>'


def figure(word, small, theme, narrow):
    ink, muted, accent = THEMES[theme]
    width, size, gap, gloss = (420, 56, 9, 19) if narrow else (846, 104, 18, 26)
    defs, body, css = {}, [], []
    base = size * .95
    x, joined = 0.0, 0.0
    for i, (part, meaning) in enumerate(PARTS):
        w = word.width(part, size)
        suffix = i > 0
        fill = accent if suffix else ink
        if suffix:  # starts closed up and in ink, then opens once
            css.append(f"@keyframes m{i}{{from{{transform:translateX({joined - x:.1f}px);fill:{ink}}}}}"
                       f".m{i}{{animation:m{i} .9s cubic-bezier(.7,0,.2,1) 1.2s backwards}}")
        body.append(f'<g class="m{i}" fill="{fill}">{word.draw(defs, x, base, part, size)}</g>')
        g = small.draw(defs, x + (w - small.width(meaning, gloss)) / 2, base + size * .62, meaning, gloss)
        body.append(f'<g class="g" fill="{muted}">{g}</g>')
        x += w + gap
        joined += w
    y = base + size * .62 + gloss * 2.4
    body.append(f'<g class="g" fill="{ink}">{small.draw(defs, 0, y, "“I will be able to solve it.”", gloss)}</g>')
    css.append("@keyframes g{from{opacity:0}}.g{animation:g .6s ease 1.9s backwards}"
               "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    paths = "".join(f'<path id="{k}" d="{d}"/>' for k, d in defs.items() if d)
    height = round(y + gloss * .6)
    name = f"word-{theme}{'-narrow' if narrow else ''}.svg"
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="çözebileceğim: I will be able to solve it">\n'
        f'<defs>{paths}</defs>\n<style>{"".join(css)}</style>\n' + "\n".join(body) + "\n</svg>\n",
        encoding="utf-8")


def main():
    word, small = Face("w", sys.argv[1], 700, 72), Face("s", sys.argv[1], 450, 18)
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        for narrow in (False, True):
            figure(word, small, theme, narrow)


if __name__ == "__main__":
    main()
