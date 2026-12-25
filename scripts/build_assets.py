#!/usr/bin/env python3
"""Draws the static panels of the profile README into assets/v2/.

Text is shaped with HarfBuzz and written as SVG paths, so the panels look the
same everywhere and need no web fonts. Every panel has a wide and a narrow
(phone) layout; the README picks one with <picture>.

  pip install fonttools brotli uharfbuzz
  python scripts/build_assets.py "path/to/BricolageGrotesque[opsz,wdth,wght].ttf"

It also writes the font subsets that scripts/stats.py embeds in CI.
"""
import io
import sys
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "v2"
FONTS = ROOT / "assets" / "fonts"

# One colour per token; the same four carry through every panel.
COBALT, NAVY, WHITE, SOFT, LINE = "#2138d4", "#111a4e", "#ffffff", "#c5cdff", "#2c3778"
AMBER, CORAL, MINT, SKY = "#ffbc33", "#ff8f70", "#72e2b2", "#8fd4ff"
TOKENS = (AMBER, CORAL, MINT, SKY)


# ------------------------------------------------------------------ type
class Face:
    def __init__(self, key, source, wght, opsz):
        self.key = key
        font = instantiateVariableFont(TTFont(source), {"wght": wght, "opsz": opsz, "wdth": 100})
        buf = io.BytesIO()
        font.save(buf)
        self.data = buf.getvalue()
        self.font = TTFont(io.BytesIO(self.data))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(self.data))

    def shape(self, s):
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        hb.shape(self.hb, b, {"kern": True, "liga": False})
        return b.glyph_infos, b.glyph_positions

    def width(self, s, size):
        return sum(p.x_advance for p in self.shape(s)[1]) * size / self.upm


class Canvas:
    def __init__(self, w, title, desc):
        self.w, self.title, self.desc = w, title, desc
        self.body, self.defs, self.css = [], {}, []

    def add(self, *s):
        self.body.extend(s)

    def text(self, x, y, s, face, size, fill=None, anchor="start"):
        """Returns the SVG for one line of text; `fill=None` inherits."""
        infos, pos = face.shape(s)
        width = sum(p.x_advance for p in pos) * size / face.upm
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        pen_x, uses = 0, []
        for info, p in zip(infos, pos):
            name = face.order[info.codepoint]
            gid = f"{face.key}{info.codepoint}"
            if gid not in self.defs:
                pen = SVGPathPen(face.glyphs)
                face.glyphs[name].draw(pen)
                self.defs[gid] = pen.getCommands()
            if self.defs[gid]:
                uses.append(f'<use href="#{gid}" x="{pen_x + p.x_offset}"/>')
            pen_x += p.x_advance
        k = size / face.upm
        f = f' fill="{fill}"' if fill else ""
        return f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})"{f}>{"".join(uses)}</g>'

    def put(self, *a, **kw):
        self.add(self.text(*a, **kw))

    def para(self, x, y, s, face, size, fill, max_w, leading=1.38, anchor="start"):
        """Word-wrapped text. Returns the baseline that follows the last line."""
        line = ""
        for word in s.split(" "):
            trial = f"{line} {word}".strip()
            if line and face.width(trial, size) > max_w:
                self.put(x, y, line, face, size, fill, anchor)
                y += size * leading
                line = word
            else:
                line = trial
        self.put(x, y, line, face, size, fill, anchor)
        return y + size * leading

    def rect(self, x, y, w, h, fill, r=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{extra}/>')

    def save(self, name, h, bg=NAVY, radius=18):
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.defs.items() if d)
        style = f"<style>{''.join(self.css)}</style>\n" if self.css else ""
        ground = f'<rect width="{self.w}" height="{h:.0f}" rx="{radius}" fill="{bg}"/>\n' if bg else ""
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{h:.0f}" viewBox="0 0 {self.w} {h:.0f}" '
            f'role="img" aria-labelledby="t d">\n<title id="t">{escape(self.title)}</title>\n'
            f'<desc id="d">{escape(self.desc)}</desc>\n<defs>{defs}</defs>\n{style}{ground}'
            + "\n".join(self.body) + "\n</svg>\n", encoding="utf-8")


# ------------------------------------------------------------------ hero
def hero(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 28 if narrow else 48
    c = Canvas(W, "Aykan Uğur. I build language models for Turkish.",
               "The Turkish word çözebileceğim splits into four tokens: çöz (solve), ebil (can), eceğ (will), "
               "im (I). Together: I will be able to solve it. Based in İzmir, open to internships and full-time roles.")

    if narrow:
        c.put(pad, 62, "Aykan Uğur", D, 46, WHITE)
        y = c.para(pad, 100, "I build language models for Turkish, and the software around them.", M, 21, SOFT, W - 2 * pad)
        size, inner, gap, chip_top = 46, 7, 6, y + 14
    else:
        c.put(pad, 92, "Aykan Uğur", D, 62, WHITE)
        c.put(pad, 134, "I build language models for Turkish, and the software around them.", M, 23, SOFT)
        size, inner, gap, chip_top = 96, 14, 10, 184
    chip_h = size * 1.44
    base = chip_top + size * 1.02

    parts = (("çöz", "solve"), ("ebil", "can"), ("eceğ", "will"), ("im", "I"))
    widths = [D.width(p, size) for p, _ in parts]
    split_w = sum(widths) + 2 * inner * len(parts) + gap * (len(parts) - 1)
    sx = (W - split_w) / 2
    jx = (W - sum(widths)) / 2
    for i, ((tok, gloss), w) in enumerate(zip(parts, widths)):
        cw = w + 2 * inner
        dx = jx - (sx + inner)  # offset that closes the word up again
        c.css.append(f"@keyframes m{i}{{0%,16%,97%,100%{{transform:translateX({dx:.1f}px)}}26%,88%{{transform:none}}}}"
                     f".m{i}{{animation:m{i} 9s cubic-bezier(.7,0,.2,1) infinite}}"
                     f"@keyframes g{i}{{0%,{27 + 4 * i}%{{opacity:0;transform:translateY(-8px)}}{33 + 4 * i}%,82%{{opacity:1;transform:none}}88%,100%{{opacity:0}}}}"
                     f".g{i}{{animation:g{i} 9s ease-out infinite}}")
        c.add(f'<g class="m{i}">')
        c.rect(sx, chip_top, cw, chip_h, TOKENS[i], 12 if narrow else 18, ' class="chip"')
        c.add(f'<g class="ink" fill="{NAVY}">', c.text(sx + inner, base, tok, D, size), "</g></g>")
        c.add(f'<g class="g{i}">',
              c.text(sx + cw / 2, chip_top + chip_h + (30 if narrow else 44), gloss, B, 20 if narrow else 28, TOKENS[i], "middle"),
              "</g>")
        sx += cw + gap
        jx += w

    c.css.append("@keyframes chip{0%,23%,89%,100%{opacity:0}31%,83%{opacity:1}}.chip{animation:chip 9s ease infinite}"
                 f"@keyframes ink{{0%,23%,89%,100%{{fill:{WHITE}}}30%,83%{{fill:{NAVY}}}}}.ink{{animation:ink 9s ease infinite}}"
                 "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    y = chip_top + chip_h + (78 if narrow else 108)
    line = "One Turkish word. In English: “I will be able to solve it.”"
    y = c.para(W / 2, y, line, M, 18 if narrow else 22, WHITE, W - 2 * pad, anchor="middle")
    y += 12 if narrow else 18
    c.add(f'<path d="M{pad} {y - 12}H{W - pad}" stroke="{WHITE}" stroke-opacity=".22"/>')
    if narrow:
        y = c.para(pad, y + 20, "İzmir, Türkiye. Open to internships and full-time roles.", B, 18, WHITE, W - 2 * pad)
        h = y + 2
    else:
        c.put(pad, y + 26, "Open to internships and full-time roles", B, 21, WHITE)
        c.put(W - pad, y + 26, "İzmir, Türkiye", M, 21, SOFT, "end")
        h = y + 56
    c.save(f"hero{'-narrow' if narrow else ''}.svg", h, COBALT, 22)


# ------------------------------------------------------------------ link buttons
def button(F, key, label, color):
    D, M, B = F
    w = round(B.width(label, 17) + 40)
    c = Canvas(w, label, label)
    c.rect(0, 0, w, 44, color, 12)
    c.put(w / 2, 28, label, B, 17, NAVY, "middle")
    c.save(f"link-{key}.svg", 44, None)


# ------------------------------------------------------------------ the dataset result
def results(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 26 if narrow else 44
    c = Canvas(W, "Turkish Wiki QA",
               "An open dataset of 75,391 question and answer pairs from Turkish Wikipedia. On XQuAD-tr, Qwen3.5-2B "
               "with a LoRA adapter trained on 3,000 rows scores 48.5 exact match and 68.0 F1. BERTurk trained on the "
               "full set scores 43.1 and 62.3. Single run.")
    c.put(pad, pad + 30, "Turkish Wiki QA", D, 34 if narrow else 40, WHITE)
    y = c.para(pad, pad + 68, "An open dataset of 75,391 question–answer pairs from Turkish Wikipedia. "
               "Answers appear verbatim in the passage, and no article is shared between train, validation and test.",
               M, 17 if narrow else 19, SOFT, W - 2 * pad)
    y = c.para(pad, y + 22, "A 2B model tuned on 3,000 of its rows scores higher than BERTurk trained on all of them.",
               B, 21 if narrow else 24, AMBER, W - 2 * pad, 1.3)

    y += 6
    c.rect(pad, y, 14, 14, AMBER, 4)
    c.put(pad + 22, y + 12.5, "Qwen3.5-2B + LoRA, 3,000 rows", M, 16, WHITE)
    lx, ly = (pad, y + 26) if narrow else (pad + 290, y)
    c.rect(lx, ly, 14, 14, SKY, 4)
    c.put(lx + 22, ly + 12.5, "BERTurk, full set", M, 16, WHITE)
    y = ly + 48

    left = pad if narrow else pad + 130
    room = W - left - pad - 56
    for metric, ours, theirs in (("Exact match", 48.5, 43.1), ("F1", 68.0, 62.3)):
        if narrow:
            c.put(pad, y, metric, B, 18, WHITE)
            y += 12
        else:
            c.put(pad, y + 36, metric, B, 19, WHITE)
        for val, color in ((ours, AMBER), (theirs, SKY)):
            bw = room * val / 100  # zero-based scale, out of 100
            c.rect(left, y, bw, 26, color, 5)
            c.put(left + bw + 10, y + 19, f"{val:.1f}", B, 18, WHITE)
            y += 32
        y += 24 if narrow else 16
    y = c.para(pad, y + 8, "Scored on XQuAD-tr, which is human-translated. Scale 0–100. Single run.",
               M, 15, SOFT, W - 2 * pad)
    c.save(f"results{'-narrow' if narrow else ''}.svg", y + pad - 22)


# ------------------------------------------------------------------ AUModel
def aumodel(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 26 if narrow else 44
    steps = ("Turkish tokenizer", "Pretraining", "Instruction tuning", "Evaluation")
    c = Canvas(W, "AUModel, a Turkish-native language model in progress",
               "Parts of the project: its own Turkish tokenizer, pretraining, instruction tuning, and an evaluation "
               "plan written down before training. Python and PyTorch.")
    c.put(pad, pad + 30, "AUModel", D, 34 if narrow else 40, WHITE)
    y = c.para(pad, pad + 68, "A Turkish-native language model, in progress. Long agglutinative words fragment badly in "
               "tokenizers built mostly on English text, so the work starts there. The evaluation plan was written "
               "before training.", M, 17 if narrow else 19, SOFT, W - 2 * pad)
    y += 4
    cols = 2 if narrow else 4
    gap = 8
    cw = (W - 2 * pad - gap * (cols - 1)) / cols
    for i, s in enumerate(steps):
        x = pad + (i % cols) * (cw + gap)
        yy = y + (i // cols) * (52 + gap)
        c.rect(x, yy, cw, 52, TOKENS[i], 10)
        c.put(x + cw / 2, yy + 32, s, B, 17, NAVY, "middle")
    y += (len(steps) // cols) * (52 + gap) - gap
    c.save(f"aumodel{'-narrow' if narrow else ''}.svg", y + pad - 6)


# ------------------------------------------------------------------ GPT from scratch
def gpt(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 26 if narrow else 44
    c = Canvas(W, "GPT from scratch",
               "A small GPT assembled piece by piece: BPE tokenizer, multi-head and grouped-query attention, KV cache, "
               "normalisation layers, transformer block, training and generation loops. Beside it, a diagram of a causal "
               "attention mask: each token attends only to itself and the tokens before it.")
    text_w = W - 2 * pad if narrow else 450
    c.put(pad, pad + 30, "GPT from scratch", D, 34 if narrow else 40, WHITE)
    y = c.para(pad, pad + 68, "A small GPT assembled piece by piece: BPE tokenizer, multi-head and grouped-query "
               "attention, KV cache, normalisation layers, the transformer block, and the training and generation loops.",
               M, 17 if narrow else 19, SOFT, text_w)
    y = c.para(pad, y + 8, "Python and PyTorch", B, 17 if narrow else 19, WHITE, text_w)

    n, cell, gap = 8, 27, 4
    side = n * cell + (n - 1) * gap
    gx = (W - side) / 2 if narrow else W - pad - side
    gy = y + 10 if narrow else pad
    for r in range(n):
        for k in range(n):
            x, yy = gx + k * (cell + gap), gy + r * (cell + gap)
            if k > r:
                c.rect(x, yy, cell, cell, LINE, 6, ' fill-opacity=".55"')
            else:
                c.rect(x, yy, cell, cell, TOKENS[k % 4], 6, f' class="row" style="animation-delay:{r * .45:.2f}s"')
    c.css.append(".row{animation:row 6s ease-in-out infinite both}@keyframes row{0%{opacity:.25}7%,88%{opacity:1}96%,100%{opacity:.25}}"
                 "@media (prefers-reduced-motion:reduce){.row{animation:none}}")
    c.put(gx + side / 2, gy + side + 28, "Causal mask: no token sees ahead", M, 16, SOFT, "middle")
    bottom = gy + side + 28 if narrow else max(y - 10, gy + side + 28)
    c.save(f"gpt{'-narrow' if narrow else ''}.svg", bottom + pad - 12)


# ------------------------------------------------------------------ other work
WORK = (
    ("eagle", "Eagle Eye", "Airborne early warning system, HAVELSAN internship. I built parts of the tactical map display.",
     "React, Electron, MapLibre, gRPC, Playwright"),
    ("bhts", "BHTS, live air tracking", "Live air-traffic map streaming OpenSky positions to the browser.",
     "C#, ASP.NET Core, SignalR, React, Leaflet"),
    ("innovatepam", "InnovatEPAM Portal", "Idea submissions, multi-stage review and analytics, built spec-first with TDD.",
     "Next.js, TypeScript, Prisma, PostgreSQL"),
    ("taylanator", "Taylanator", "An Akinator-style guessing game that works out what you have in mind.",
     "Python, machine learning"),
)


def work(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 26 if narrow else 44
    for i, (key, name, line, stack) in enumerate(WORK):
        c = Canvas(W, name, f"{line} {stack}.")
        c.put(pad, 42, name, D, 25, WHITE)
        y = c.para(pad, 72, line, M, 17, SOFT, W - 2 * pad)
        y = c.para(pad, y + 2, stack, B, 15, TOKENS[i], W - 2 * pad)
        c.save(f"work-{key}{'-narrow' if narrow else ''}.svg", y + 4, NAVY, 14)


# ------------------------------------------------------------------ background and tools
TIMELINE = (
    ("2018–20", "Software for a VEX robotics team, Turkish national champions three times"),
    ("2022–27", "B.Sc. Software Engineering, İzmir University of Economics. GPA 3.67, top three"),
    ("2026", "Software development intern at HAVELSAN, Ankara"),
    ("2026", "ISTQB Certified Tester, Foundation Level, and EPAM A!Tech Bootcamp"),
    ("Now", "Student assistant for SE 321, and building AUModel"),
)
TOOLS = (
    ("Models", ("Python", "PyTorch", "Transformers", "PEFT", "TensorFlow", "scikit-learn", "MATLAB")),
    ("Languages", ("C#", "C++", "Java", "TypeScript", "JavaScript")),
    ("Apps and data", (".NET", "React", "Next.js", "Flutter", "Android", "gRPC", "SignalR", "PostgreSQL", "Prisma")),
    ("Craft", ("Docker", "Linux", "GitHub Actions", "Playwright", "Vitest", "Unity", "Blender", "Figma", "Arduino")),
)


def about(F, narrow):
    D, M, B = F
    W = 420 if narrow else 846
    pad = 26 if narrow else 44
    c = Canvas(W, "Background and tools",
               "; ".join(f"{a}: {b}" for a, b in TIMELINE) + ". Tools. " +
               ". ".join(f"{g}: {', '.join(t)}" for g, t in TOOLS) + ".")
    c.put(pad, pad + 24, "So far", D, 30, WHITE)
    y = pad + 68
    col = 0 if narrow else 112
    for i, (when, what) in enumerate(TIMELINE):
        color = AMBER if when == "Now" else SKY
        c.put(pad, y, when, B, 17, color)
        if narrow:
            y += 25
        y = c.para(pad + col, y, what, M, 17, WHITE, W - 2 * pad - col) + (14 if narrow else 6)

    y += 24
    c.put(pad, y, "Tools", D, 30, WHITE)
    y += 22
    for i, (group, items) in enumerate(TOOLS):
        c.put(pad, y + 22, group, B, 17, TOKENS[i])
        x0 = pad if narrow else pad + 150
        if narrow:
            y += 34
        x = x0
        for item in items:
            w = M.width(item, 16) + 22
            if x + w > W - pad:
                x, y = x0, y + 39
            c.rect(x, y, w, 33, TOKENS[i], 8)
            c.put(x + 11, y + 22, item, M, 16, NAVY)
            x += w + 6
        y += 51
    c.save(f"about{'-narrow' if narrow else ''}.svg", y + pad - 18)


# ------------------------------------------------------------------ fonts for stats.py
def font_subsets(faces):
    FONTS.mkdir(parents=True, exist_ok=True)
    chars = "".join(map(chr, range(32, 127))) + "çğıöşüÇĞİÖŞÜ–’“”"
    for face, name in ((faces[0], "display"), (faces[1], "text")):
        font = TTFont(io.BytesIO(face.data))
        opts = Options()
        opts.flavor = "woff2"
        opts.name_IDs = ["*"]
        sub = Subsetter(opts)
        sub.populate(text=chars)
        sub.subset(font)
        font.flavor = "woff2"
        font.save(FONTS / f"{name}.woff2")


def main():
    src = sys.argv[1]
    faces = (Face("d", src, 800, 72), Face("m", src, 450, 18), Face("b", src, 700, 24))
    OUT.mkdir(parents=True, exist_ok=True)
    for narrow in (False, True):
        for panel in (hero, results, aumodel, gpt, work, about):
            panel(faces, narrow)
    for key, label, color in (("website", "aykanugur.com", AMBER), ("huggingface", "Hugging Face", CORAL),
                              ("linkedin", "LinkedIn", MINT), ("email", "Email me", SKY)):
        button(faces, key, label, color)
    font_subsets(faces)


if __name__ == "__main__":
    main()
