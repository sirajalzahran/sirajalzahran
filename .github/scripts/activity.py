"""Draws the contribution year as a skyline. activity.py [days.json] (default: GitHub API)"""
import json, os, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USER = os.environ.get("REPO", "sirajalzahran/").split("/")[0]
RAMP = {
    "dark": ["#252D38", "#234A8F", "#3B82F6", "#7DB2FB", "#DBE7FD"],
    "light": ["#E3E8ED", "#BCD3FB", "#7DB2FB", "#3B82F6", "#1D4FB8"],
}
TALL = [3, 16, 34, 54, 76]
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch():
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GH_TOKEN"]},
    )
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[d["date"], LEVEL[d["contributionLevel"]]] for w in weeks for d in w["contributionDays"]]


def shade(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def draw(cells, ramp):
    cols = max(c for c, _ in cells) + 1
    u, dx, dy, side = 15, 6, 9, 10
    width, height = cols * u + 7 * dx + 4, 88 + 7 * dy + 8
    css = "@keyframes w{0%,14%,100%{transform:translateY(0)}7%{transform:translateY(-7px)}}g g{animation:w 7s ease-in-out infinite}"
    css += "".join(f".w{c}{{animation-delay:{c * .09:.2f}s}}" for c in range(cols))
    css += "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    # one symbol per level keeps the file small
    defs = ""
    for i, color in enumerate(ramp):
        h = TALL[i]
        defs += (
            f'<g id="b{i}"><path fill="{shade(color, .78)}" d="M0 {-h}h{side}V0H0z"/>'
            f'<path fill="{shade(color, .6)}" d="M{side} {-h}l3 -5V-5L{side} 0z"/>'
            f'<path fill="{color}" d="M0 {-h}l3 -5h{side}l-3 5z"/></g>'
        )
    body = ""
    for (c, r), level in sorted(cells.items(), key=lambda i: (i[0][1], i[0][0])):
        body += f'<g class="w{c}"><use href="#b{level}" x="{c * u + r * dx}" y="{88 + r * dy}"/></g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img"><title>GitHub contributions over the last year</title><style>{css}</style><defs>{defs}</defs><g>{body}</g></svg>'


def main():
    days = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch()
    first = date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7
    cells = {}
    for d, level in days:
        n = (date.fromisoformat(d) - first).days + pad
        cells[n // 7, n % 7] = level
    cut = max(c for c, _ in cells) - 22
    recent = {(c - cut, r): v for (c, r), v in cells.items() if c >= cut}
    for theme, ramp in RAMP.items():
        (ROOT / f"art/activity-{theme}.svg").write_text(draw(cells, ramp))
        (ROOT / f"art/activity-mobile-{theme}.svg").write_text(draw(recent, ramp))


if __name__ == "__main__":
    main()
