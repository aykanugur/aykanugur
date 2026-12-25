#!/usr/bin/env python3
"""Draws the live panel of the README (assets/v2 style) from the GitHub API.

Runs in CI (.github/workflows/update-profile.yml); standard library only.
Writes the wide panel to the given path and a phone layout beside it
(`-narrow` suffix).

  GITHUB_TOKEN=... python3 scripts/stats.py dist/stats.svg

The language chart counts the *primary language of each public, non-fork
repository*: bytes-per-language is dominated by generated files (for example
Unity shader code). The profile repo itself is left out.
"""
import base64
import datetime
import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "aykanugur")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/stats.svg")

NAVY, WHITE, SOFT, LINE = "#111a4e", "#ffffff", "#c5cdff", "#2c3778"
AMBER, CORAL, MINT, SKY = "#ffbc33", "#ff8f70", "#72e2b2", "#8fd4ff"
TOKENS = (AMBER, CORAL, MINT, SKY)


# ------------------------------------------------------------------ data
def request(url, body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    user = request(f"https://api.github.com/users/{OWNER}")
    repos, page = [], 1
    while True:
        batch = request(f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    calendar = None
    try:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
                      "weeks{contributionDays{contributionCount date}}}}}}",
             "variables": {"u": OWNER}}
        res = request("https://api.github.com/graphql", q)
        calendar = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except Exception as exc:  # keep the page alive without the contribution figures
        print("warning: contributions unavailable:", exc, file=sys.stderr)
    return user, repos, calendar


# ------------------------------------------------------------------ drawing
def font_css():
    css = []
    for fn, family in (("display", "AUDisplay"), ("text", "AUText")):
        b64 = base64.b64encode((ROOT / "assets" / "fonts" / f"{fn}.woff2").read_bytes()).decode()
        css.append(f"@font-face{{font-family:{family};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(css)


def text(x, y, s, size, fill=WHITE, anchor="start", family="AUText"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family},system-ui,sans-serif" font-size="{size}" '
            f'fill="{fill}"{a}>{escape(str(s))}</text>')


def calendar_grid(cal, x0, y0, width):
    weeks = cal["weeks"]
    pitch = width / len(weeks)
    cell = pitch * .78
    # shade by quartile of active days, so a few busy days do not wash out the rest
    active = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    cuts = [active[len(active) * q // 4] for q in (1, 2, 3)] if active else [1, 2, 3]
    out, last_month, last_x = [], None, -99
    for i, w in enumerate(weeks):
        days = w["contributionDays"]
        month = datetime.date.fromisoformat(days[0]["date"]).strftime("%b")
        x = x0 + i * pitch
        if month != last_month:
            if x - last_x > 26 and x < x0 + width - 20:
                out.append(text(x, y0 - 8, month, 12, SOFT))
                last_x = x
            last_month = month
        for d in days:
            row = datetime.date.fromisoformat(d["date"]).isoweekday() % 7  # Sunday on top
            c = d["contributionCount"]
            fill, op = (LINE, .7) if c == 0 else (AMBER, (.4, .6, .8, 1)[sum(c > t for t in cuts)])
            out.append(f'<rect x="{x:.1f}" y="{y0 + row * pitch:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                       f'rx="{cell * .22:.1f}" fill="{fill}" fill-opacity="{op}"/>')
    return "".join(out), y0 + 7 * pitch


def render(user, repos, cal, narrow=False):
    W, pad = (420, 26) if narrow else (846, 44)
    own = [r for r in repos if not r["fork"] and not r["private"] and r["name"].lower() != OWNER.lower()]
    ranked = Counter(r["language"] for r in own if r["language"]).most_common()
    rows = ranked if len(ranked) <= 6 else ranked[:5] + [("Other", sum(c for _, c in ranked[5:]))]

    n_repos, year = user["public_repos"], user["created_at"][:4]
    total = cal["totalContributions"] if cal else None

    body = [text(pad, pad + 24, "On GitHub", 30, family="AUDisplay")]
    summary = [f"{n_repos} public repositories", f"on GitHub since {year}"]
    if total is not None:
        summary.insert(1, f"{total:,} contributions in the past year")
    y = pad + 60
    if narrow:
        for line in summary:
            body.append(text(pad, y, line[0].upper() + line[1:], 17, SOFT))
            y += 24
    else:
        body.append(text(pad, y, ", ".join(summary) + ".", 18, SOFT))
        y += 24

    y += 24
    body.append(text(pad, y, "Main language of each public repository", 17))
    y += 28
    bar_x = pad + 110
    bar_w = W - bar_x - pad - 36
    top = max((c for _, c in rows), default=1)
    for i, (name, count) in enumerate(rows):
        w = max(8, bar_w * count / top)
        body.append(text(pad, y + 13, name, 16))
        body.append(f'<rect x="{bar_x}" y="{y}" width="{w:.1f}" height="17" rx="5" fill="{TOKENS[i % 4]}"/>')
        body.append(text(bar_x + w + 10, y + 14, count, 16, SOFT))
        y += 28

    if cal:
        y += 26
        body.append(text(pad, y, "Contributions, past twelve months", 17))
        grid, y = calendar_grid(cal, pad, y + 36, W - 2 * pad)
        body.append(grid)

    today = datetime.datetime.now(datetime.timezone.utc)
    body.append(text(pad, y + 30, f"Updated {today.day} {today.strftime('%B %Y')}", 14, SOFT))
    h = int(y + 52)

    desc = (f"{', '.join(summary)}. Main language of each public repository: "
            + ", ".join(f"{n} {c}" for n, c in rows) + ".")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">\n'
        f'<title id="t">On GitHub</title>\n<desc id="d">{escape(desc)}</desc>\n<style>{font_css()}</style>\n'
        f'<rect width="{W}" height="{h}" rx="18" fill="{NAVY}"/>\n' + "\n".join(body) + "\n</svg>\n"
    )


if __name__ == "__main__":
    data = fetch()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for narrow, path in ((False, OUT), (True, OUT.with_name(f"{OUT.stem}-narrow{OUT.suffix}"))):
        svg = render(*data, narrow=narrow)
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path} ({len(svg)/1024:.1f} KB)")
