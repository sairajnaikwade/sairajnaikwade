# Adapted from Yadavbalbir's GitHub Profile Alive. See scripts/CREDIT.md.
"""Draws profile/fish.svg: a fish tank built from the last 12 months of the contribution graph.
Every day with contributions stays as it is. The fish swims only through the empty days and eats
a small food dot in each one, then the food comes back and it loops.
Real data from the GitHub GraphQL API. Standard library only.

Usage: GITHUB_TOKEN=... python3 scripts/fish.py <github-user> <output.svg> [--accent "#d7ff3c"]
"""
import math
import os
import sys
from collections import deque

from city import fetch, level

P, S = 15, 12            # cell pitch, cell size
GX, GY = 34, 62          # grid origin inside the panel
SPEED = 68.0             # px per second: a calm swim
SCALE = 1.25             # fish size
ACCENT = "#d7ff3c"  # set with --accent


def palette(accent):
    """Empty-day tile + four contribution levels, mixed from the accent into the tank colour."""
    a = [int(accent[i:i + 2], 16) for i in (1, 3, 5)]
    base = (11, 18, 48)
    return ["#ffffff"] + ["#" + "".join(f"{round(b + (x - b) * t):02x}" for x, b in zip(a, base)) for t in (.22, .42, .68)] + [accent]


CELLS = palette(ACCENT)
FOOD = "#9fe8ff"
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'


def center(c, r):
    return GX + c * P + S / 2, GY + r * P + S / 2


def route_through_empty(empty, start_xy):
    """Visit every empty day, moving only through empty days where possible (shortest hops)."""
    left = set(empty)
    cur = min(left, key=lambda e: math.dist(center(*e), start_xy))
    order = [cur]
    left.discard(cur)
    while left:
        seen, q, found = {cur: None}, deque([cur]), None
        while q:
            node = q.popleft()
            if node in left:
                found = node
                break
            c, r = node
            for nb in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if nb in empty and nb not in seen:
                    seen[nb] = node
                    q.append(nb)
        if found is None:  # the rest is cut off by contribution days: hop over to the nearest
            found = min(left, key=lambda e: math.dist(center(*e), center(*cur)))
            hop = [found]
        else:
            hop, node = [], found
            while node != cur:
                hop.append(node)
                node = seen[node]
            hop.reverse()
        for h in hop:
            order.append(h)
            left.discard(h)
        cur = found
    return order


def smooth(points, rc=6.5):
    """Polyline -> path with rounded corners. Returns path data, total length and the
    distance along the path where each input point is reached."""
    def qlen(a, b, c):
        n, total, prev = 12, 0.0, a
        for i in range(1, n + 1):
            t = i / n
            p = ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1])
            total += math.dist(prev, p)
            prev = p
        return total

    d = [f"M{points[0][0]:.1f} {points[0][1]:.1f}"]
    at, pos, dist = [0.0], points[0], 0.0
    for i in range(1, len(points)):
        v = points[i]
        if i == len(points) - 1:
            dist += math.dist(pos, v)
            d.append(f"L{v[0]:.1f} {v[1]:.1f}")
            at.append(dist)
            break
        a, b = points[i - 1], points[i + 1]
        lin, lout = math.dist(a, v), math.dist(v, b)
        if lin == 0 or lout == 0:
            at.append(dist)
            continue
        r = min(rc, lin / 2, lout / 2)
        p1 = (v[0] + (a[0] - v[0]) / lin * r, v[1] + (a[1] - v[1]) / lin * r)
        p2 = (v[0] + (b[0] - v[0]) / lout * r, v[1] + (b[1] - v[1]) / lout * r)
        dist += math.dist(pos, p1)
        d.append(f"L{p1[0]:.1f} {p1[1]:.1f}")
        ql = qlen(p1, v, p2)
        at.append(dist + ql / 2)
        dist += ql
        d.append(f"Q{v[0]:.1f} {v[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
        pos = p2
    return " ".join(d), dist, at


def fish_shape():
    """Mouth at (0,0), facing +x. Symmetric top and bottom so it looks right in any direction."""
    return (
        '<g><polygon points="-21,0 -32,-10 -28,0 -32,10" fill="#ff8a3d">'
        '<animateTransform attributeName="transform" type="rotate" values="-14 -21 0;14 -21 0;-14 -21 0" dur=".7s" repeatCount="indefinite"/></polygon></g>'
        '<path d="M-15 -6 Q-10 -15 -3 -6 Z M-15 6 Q-10 15 -3 6 Z" fill="#ff8a3d"/>'
        '<ellipse cx="-10" cy="0" rx="12" ry="8" fill="url(#fb)"/>'
        '<path d="M-15 -6 Q-12 0 -15 6" stroke="#ffffff" stroke-opacity=".45" stroke-width="1.4" fill="none"/>'
        '<circle cx="-5" cy="0" r="2.6" fill="#ffffff"/><circle cx="-4.4" cy="0" r="1.3" fill="#0d1117"/>'
        '<polygon points="-2,0 2.5,-1 2.5,1" fill="#0b1630">'
        '<animate attributeName="points" values="-2,0 2.5,-1 2.5,1;-3,0 2.5,-4.5 2.5,4.5;-2,0 2.5,-1 2.5,1" dur=".45s" repeatCount="indefinite"/></polygon>'
    )


def render(weeks, total):
    n = len(weeks)
    W = GX * 2 + n * P - (P - S)
    H = GY + 7 * P - (P - S) + 48
    days = {}
    for c, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            days[(c, d["weekday"])] = d["contributionCount"]
    empty = {k for k, v in days.items() if v == 0}
    active = len(days) - len(empty)

    entry = (-50.0, GY + 3 * P + S / 2)
    order = route_through_empty(empty, entry) if empty else []
    pts = [entry] + [center(*e) for e in order] + [(W + 50.0, center(*order[-1])[1] if order else entry[1])]
    path, L, at = smooth(pts)
    move = L / SPEED
    T = move + 2.5
    eaten = {}
    for i, e in enumerate(order):
        eaten.setdefault(e, at[i + 1] / SPEED / T)
    back = (move + .4) / T

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Fish tank: a fish swims through the empty days of the contribution graph and eats the food in them.">',
         '<defs><linearGradient id="tank" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#121a46"/><stop offset=".6" stop-color="#0a1230"/><stop offset="1" stop-color="#05141c"/></linearGradient>'
         '<linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fe8ff" stop-opacity=".09"/><stop offset="1" stop-color="#9fe8ff" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="fb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb347"/><stop offset="1" stop-color="#ff6a3d"/></linearGradient>'
         f'<clipPath id="panel"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>',
         f'<g clip-path="url(#panel)"><rect width="{W}" height="{H}" fill="url(#tank)"/>']
    for i, x in enumerate((120, 420, 700)):  # light rays, swaying
        o.append(f'<polygon points="{x},0 {x + 70},0 {x + 150},{H} {x + 20},{H}" fill="url(#ray)">'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;{18 - i * 9} 0;0 0" dur="{9 + i * 2}s" repeatCount="indefinite"/></polygon>')
    for i in range(9):  # bubbles rising from the floor
        x = 40 + (i * 97) % (W - 80)
        o.append(f'<circle cx="{x}" cy="{H + 10}" r="{1.6 + i % 3}" fill="none" stroke="#bfefff" stroke-opacity=".35">'
                 f'<animate attributeName="cy" values="{H + 10};-10" dur="{7 + i % 4 * 1.5}s" begin="{i * .9:.1f}s" repeatCount="indefinite"/></circle>')

    for (c, r), cnt in days.items():
        x, y = GX + c * P, GY + r * P
        if cnt:
            o.append(f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="2.5" fill="{CELLS[level(cnt)]}"/>')
        else:
            o.append(f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="2.5" fill="#ffffff" fill-opacity=".05"/>')
    for (c, r), k in eaten.items():  # food dots in the empty days
        cx, cy = center(c, r)
        g = min(back + c / n * .06, .985)
        o.append(f'<circle cx="{cx}" cy="{cy}" r="1.8" fill="{FOOD}">'
                 f'<animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;{k:.4f};{k + .002:.4f};{g:.4f};{min(g + .01, .995):.4f};1" dur="{T:.2f}s" repeatCount="indefinite"/></circle>')

    motion = f'path="{path}" rotate="auto" keyPoints="0;1;1" keyTimes="0;{move / T:.4f};1" calcMode="linear" dur="{T:.2f}s" repeatCount="indefinite"'
    for i in range(1, 4):  # bubble trail
        o.append(f'<circle cx="{-34 * SCALE - i * 8}" cy="{(-1) ** i * 3}" r="{3 - i * .6}" fill="none" stroke="#ffffff" stroke-opacity="{.5 - i * .1:.2f}" stroke-width="1.1">'
                 f'<animateMotion {motion}/></circle>')
    o.append(f'<g><g transform="scale({SCALE})">{fish_shape()}</g><animateMotion {motion}/></g>')

    o.append(f'<text x="{GX}" y="36" {MONO} font-size="14" font-weight="600" fill="{ACCENT}">~/fish-tank</text>')
    o.append(f'<text x="{W - GX}" y="36" {MONO} font-size="12" fill="#8f9bc4" text-anchor="end">the fish only eats empty days. the commits stay.</text>')
    o.append(f'<text x="{GX}" y="{H - 18}" {MONO} font-size="12" fill="#8f9bc4">{active} active days · {total:,} contributions · {len(empty)} empty days of fish food</text>')
    o.append(f'<text x="{W - GX}" y="{H - 18}" {MONO} font-size="12" fill="#5d6890" text-anchor="end">refilled daily</text>')
    o.append(f'</g><rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>')
    return "".join(o)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--accent" in args:
        i = args.index("--accent")
        ACCENT = args[i + 1]
        CELLS[:] = palette(ACCENT)
        del args[i:i + 2]
    login, out = args[0], args[1]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    data = fetch(login, token)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(render(data["weeks"], data["total"]))
    print(f"wrote {out}")

