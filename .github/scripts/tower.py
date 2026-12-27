"""Visitor tower for the profile README: one issue, one layer.

tower.py          redraw from data/tower.json
tower.py play     add a layer for every open issue titled "layer: <color>"
                  (needs GH_TOKEN and REPO)
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE, README, ART = ROOT / "data/tower.json", ROOT / "README.md", ROOT / "art"
REPO = os.environ.get("REPO", "sirajalzahran/sirajalzahran")
OWNER = REPO.split("/")[0]
COLORS = {"sky": "#7DB2FB", "blue": "#3B82F6", "navy": "#1D4FB8"}
SHOWN = 8


def shade(color, k):
    return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def brick(y, name, color, css=""):
    # an isometric slab: long face carries the name
    w, d, h = 250, 110, 36
    ax, ay, bx, by = w * .866, w * .5, d * .866, d * .5
    left, front, right = (0, by), (bx * 0 + ax, by + ay), (ax + bx, ay)
    size = min(20, 380 / max(len(name) + 1, 1))
    return (
        f'<g {css}><g transform="translate(26 {y})">'
        f'<path fill="{shade(color, .66)}" d="M{left[0]} {left[1]}L{front[0]} {front[1]}v{h}L{left[0]} {left[1] + h}z"/>'
        f'<path fill="{shade(color, .82)}" d="M{right[0]} {right[1]}L{front[0]} {front[1]}v{h}L{right[0]} {right[1] + h}z"/>'
        f'<path fill="{color}" d="M{bx} 0L{right[0]} {right[1]}L{front[0]} {front[1]}L{left[0]} {left[1]}z"/>'
        f'<text transform="matrix(.866 .5 0 1 {left[0]} {left[1]})" x="16" y="{h / 2 + size * .36:.1f}" font-size="{size:.1f}" fill="#fff">@{name}</text>'
        "</g></g>"
    )


def draw(state):
    layers = [(OWNER, "#4B5563")] + [(n, COLORS[c]) for n, c in state["layers"][-SHOWN:]]
    step, height = 40, 40 * len(layers) + 200
    css = "text{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-weight:700}@keyframes drop{0%{transform:translateY(-70px);opacity:0}12%{transform:translateY(0);opacity:1}100%{transform:translateY(0)}}.new{animation:drop 5s cubic-bezier(.3,0,.2,1) infinite}@media(prefers-reduced-motion:reduce){.new{animation:none}}"
    top = height - 222
    body = "".join(
        brick(top - i * step, n, c, 'class="new"' if i and i == len(layers) - 1 else "") for i, (n, c) in enumerate(layers)
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 364 {height}" width="364" height="{height}" role="img"><title>Visitor tower</title><style>{css}</style>{body}</svg>'


def render(state):
    n, v = state["total"], state["version"]
    for old in ART.glob("tower-*.svg"):
        old.unlink()
    # a new file name every time, so GitHub's image cache never shows an old tower
    (ART / f"tower-{v}.svg").write_text(draw(state), encoding="utf-8")
    picks = "\n".join(
        f'<a href="https://github.com/{REPO}/issues/new?title=layer%3A%20{c}&body=Press%20the%20green%20button%20to%20drop%20your%20layer."><img src="art/pick-{c}.svg" width="36" alt="Add a {c} layer"></a>'
        for c in COLORS
    )
    count = f"{n} layer{'s' * (n != 1)} so far." if n else "No visitors yet. The first layer is yours."
    new = f'<!-- tower:start -->\n<p align="center">\n{picks}\n</p>\n\n<p align="center">\n<img src="art/tower-{v}.svg" width="180" alt="Tower of visitor layers">\n<br>{count}\n</p>\n<!-- tower:end -->'
    md = README.read_text(encoding="utf-8")
    README.write_text(re.sub(r"<!-- tower:start -->.*?<!-- tower:end -->", lambda _: new, md, flags=re.S), encoding="utf-8")
    STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")


def add(state, user, color):
    """One layer per person: coming back moves you to the top."""
    known = user in state["people"]
    state["layers"] = ([l for l in state["layers"] if l[0] != user] + [[user, color]])[-50:]
    if not known:
        state["people"].append(user)
        state["total"] = len(state["people"])
    state["version"] += 1


def sh(*cmd):
    return subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True).stdout


def main():
    state = json.loads(STATE.read_text(encoding="utf-8"))
    if sys.argv[1:] != ["play"]:
        return render(state)
    issues = json.loads(sh("gh", "issue", "list", "-R", REPO, "--state", "open", "--limit", "100", "--json", "number,title,author"))
    done = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        m = re.fullmatch(r"layer: ?([a-z]+)", issue["title"].strip().lower())
        user = issue["author"]["login"]
        if m and m[1] in COLORS and re.fullmatch(r"[A-Za-z0-9-]{1,39}", user):
            add(state, user, m[1])
            done.append((issue["number"], user, m[1]))
    if not done:
        return
    render(state)
    sh("git", "add", "-A", "README.md", "data", "art")
    sh("git", "commit", "-m", f"Add a layer by {done[-1][1]}")
    sh("git", "pull", "--rebase")
    sh("git", "push")
    for number, user, color in done:
        sh("gh", "issue", "close", str(number), "-R", REPO, "--comment", f"Your {color} layer is on the tower. See it on https://github.com/{OWNER}")


if __name__ == "__main__":
    main()
