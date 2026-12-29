"""Draws the last year of GitHub contributions as one turn of a chart-recorder disc.

One ink stroke per day, longer for busier days, red for the busiest. Standard library only.
Lettering is pre-outlined from Instrument Serif (OFL) and Special Elite (Apache 2.0).
Usage: GITHUB_TOKEN=... python plotter/plot.py <login> [--data days.json]
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import urllib.request

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent / "assets"
TYPE = json.loads((HERE / "lettering.json").read_text())
W, H, CX, CY = 1200, 520, 918, 260
R0, R1 = 92, 206  # quiet day, busiest day

THEMES = {
    "light": dict(paper="#f7f5ef", edge="#d9d4c5", grid="#cfd6cf", ink="#1b1d1a", soft="#5c6056", pen="#2f3f63", red="#b4432f"),
    "dark": dict(paper="#1b1a17", edge="#36342d", grid="#35382f", ink="#f2f0ea", soft="#b5b2a6", pen="#c9d3ea", red="#e07a5f"),
}
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "chart-recorder"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    weeks = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def at(angle, r):
    return CX + r * math.cos(angle), CY + r * math.sin(angle)


def day_angle(day):
    start = dt.date(day.year, 1, 1)
    return 2 * math.pi * (day - start).days / (dt.date(day.year + 1, 1, 1) - start).days - math.pi / 2


def typed(text, size, x, y, colour):
    """Typewriter text, built from shared glyphs so each letter is stored once."""
    k, pen, out = size / 200, 0.0, []
    for ch in text:
        if ch != " ":
            out.append(f'<use href="#g{ord(ch)}" x="{pen:.0f}"/>')
        pen += TYPE["glyphs"][ch][0]
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" fill="{colour}">{"".join(out)}</g>', x + pen * k


def draw(days, t):
    rnd = random.Random(0)  # same hand every run
    total, top = sum(days.values()), max(max(days.values()), 1)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Karthik Nagapuri, goes by Zero. {total} contributions in the last year.">',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{t["paper"]}" stroke="{t["edge"]}" stroke-width="1.5"/>']

    o.append("<defs>" + "".join(f'<path id="g{ord(c)}" d="{d}"/>' for c, (_, d) in TYPE["glyphs"].items() if d) + "</defs>")

    # printed chart paper: rings and curved hour lines, the way recorder discs are ruled
    o.append(f'<g fill="none" stroke="{t["grid"]}" stroke-width="1">')
    for i in range(6):
        o.append(f'<circle cx="{CX}" cy="{CY}" r="{R0 + i * (R1 - R0) / 5:.1f}"/>')
    for m in range(12):
        a = day_angle(dt.date(2026, m + 1, 1))
        (x0, y0), (x1, y1), (x2, y2) = at(a, R0), at(a + 0.05, (R0 + R1) / 2), at(a, R1 + 8)
        o.append(f'<path d="M{x0:.1f} {y0:.1f}Q{x1:.1f} {y1:.1f} {x2:.1f} {y2:.1f}"/>')
    o.append("</g>")
    for m, name in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()):
        a = day_angle(dt.date(2026, m + 1, 15))
        x, y = at(a, R1 + 24)
        turn = math.degrees(a) + 90
        if 90 < turn % 360 < 270:
            turn += 180
        label, width = typed(name, 14, 0, 0, t["soft"])
        o.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f}) translate({-width / 2:.1f} 4.5)">{label}</g>')

    # the pen: one stroke per day, red on the busiest
    strokes = {"pen": [], "red": []}
    for iso, n in sorted(days.items()):
        a = day_angle(dt.date.fromisoformat(iso)) + rnd.uniform(-0.003, 0.003)
        r = R0 + 3 + (R1 - R0 - 3) * math.sqrt(n / top) if n else R0 + 2.5
        (x0, y0), (x2, y2) = at(a, R0 - rnd.uniform(0, 2)), at(a + rnd.uniform(-0.006, 0.006), r)
        x1, y1 = at(a + rnd.uniform(-0.008, 0.008), (R0 + r) / 2)
        strokes["red" if n == top else "pen"].append(f"M{x0:.1f} {y0:.1f}Q{x1:.1f} {y1:.1f} {x2:.1f} {y2:.1f}")
    for pen, d in strokes.items():
        o.append(f'<path fill="none" stroke="{t[pen]}" stroke-width="2.1" stroke-linecap="round" d="{"".join(d)}"/>')
    o.append(f'<path transform="translate({CX} {CY})" fill="{t["ink"]}" d="{TYPE["zero"]}"/>')

    for key, colour in (("name1", "ink"), ("name2", "ink"), ("aka", "red")):
        o.append(f'<path fill="{t[colour]}" d="{TYPE[key]}"/>')
    o.append(typed("Wearables, the apps around them,", 21, 68, 374, t["soft"])[0])
    o.append(typed("and speech tools for Indian languages.", 21, 68, 404, t["soft"])[0])
    count, x = typed(f"{total:,}", 17, 68, 470, t["red"])
    o.append(count + typed(" contributions this past year, one ink stroke per day", 17, x, 470, t["soft"])[0] + "</svg>")
    return "".join(o)


def main():
    days = json.loads(pathlib.Path(sys.argv[3]).read_text()) if "--data" in sys.argv else fetch(sys.argv[1])
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"disc-{name}.svg").write_text(draw(days, theme) + "\n")
    print(f"{sum(days.values())} contributions over {len(days)} days")


if __name__ == "__main__":
    main()
