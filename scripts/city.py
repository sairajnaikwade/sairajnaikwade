import html
# Adapted from Yadavbalbir's GitHub Profile Alive. See scripts/CREDIT.md.
"""Isometric rendering of a simulated activity calendar."""
import datetime as dt
import math
ACCENT = "#55f4cf"

def level(cnt):
    return 0 if cnt == 0 else 1 if cnt < 10 else 2 if cnt < 20 else 3 if cnt < 35 else 4


FONT = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"'
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'


def countup(x, y, value, begin, size, fill, anchor="start", weight=800, suffix=""):
    """Number that counts up from 0 to value. SMIL <set> swaps a few text frames."""
    steps = max(2, min(16, value + 1))
    out = []
    for k in range(steps):
        frac = 1 - (1 - k / (steps - 1)) ** 3  # ease out
        v = round(value * frac)
        t = begin + k * .07
        nxt = f'<set attributeName="opacity" to="0" begin="{t + .07:.2f}s"/>' if k < steps - 1 else ""
        out.append(f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" opacity="0">'
                   f'{v:,}{suffix}<set attributeName="opacity" to="1" begin="{t:.2f}s"/>{nxt}</text>')
    return "".join(out)


def appear(inner, begin, dy=14):
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur=".5s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" begin="{begin:.2f}s" dur=".5s" fill="freeze"/>{inner}</g>')


def render(d):
    W, H = 1200, 720
    weeks = d["weeks"]
    n = len(weeks)
    wx, wy, dx, dy = 11.2, 6.5, -11.2, 6.5  # one week step, one weekday step (isometric)
    ox, oy, HMAX = 236, 238, 118
    mx = max(c["contributionCount"] for w in weeks for c in w["contributionDays"]) or 1
    cells = [(c, day["weekday"], day["contributionCount"], day["date"]) for c, w in enumerate(weeks) for day in w["contributionDays"]]
    cells.sort(key=lambda e: (e[0] + e[1], e[0]))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<defs><radialGradient id="sky" cx="35%" cy="25%" r="95%"><stop offset="0" stop-color="#1a1f48"/><stop offset=".55" stop-color="#0a0b1f"/><stop offset="1" stop-color="#03030a"/></radialGradient>'
         '<linearGradient id="shoot" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
         f'<radialGradient id="halo"><stop offset="0" stop-color="{ACCENT}" stop-opacity=".55"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#sky)"/>']

    # sky: twinkling stars and two shooting stars
    for i in range(70):
        sx, sy, r = (i * 211 + 37) % W, (i * 97 + 11) % 330, .7 + (i % 3) * .45
        o.append(f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="#fff" opacity=".4"><animate attributeName="opacity" values=".1;.9;.1" dur="{2.5 + i % 6 * .7:.1f}s" begin="{i % 7 * .4:.1f}s" repeatCount="indefinite"/></circle>')
    for k, (y0, dur, beg) in enumerate([(70, 9, 2.5), (150, 13, 7)]):
        o.append(f'<g opacity="0"><rect x="0" y="0" width="120" height="2" rx="1" fill="url(#shoot)" transform="rotate(20)"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="{200 + k * 300} {y0 - 60};{620 + k * 300} {y0 + 90}" keyTimes="0;1" dur="1.1s" begin="{beg}s;shoot{k}.end+{dur}s" id="shoot{k}" fill="freeze"/>'
                 f'<animate attributeName="opacity" values="0;1;0" dur="1.1s" begin="{beg}s;shoot{k}.end+{dur}s"/></g>')

    def P(c, r, h=0.0):
        return (ox + c * wx + r * dx, oy + c * wy + r * dy - h)

    def pts(ps):
        return " ".join(f"{round(a)},{round(b)}" for a, b in ps)

    # the city: rises as a wave, then a ripple runs along it forever
    LOOP, RIPPLE_START = 5.0, 4.2
    peak_xy = None
    for c, r, cnt, date in cells:
        h = 2.0 if cnt == 0 else 7 + (HMAX - 7) * (cnt / mx) ** .6
        lift = 9 if cnt == 0 else 26
        hue = (110 - c / max(n - 1, 1) * 260) % 360
        lt = 16 if cnt == 0 else 40 + 6 * level(cnt)

        def faces(hh):
            A, B, C, D = P(c, r, hh), P(c + 1, r, hh), P(c + 1, r + 1, hh), P(c, r + 1, hh)
            b, cc_, dd = P(c + 1, r), P(c + 1, r + 1), P(c, r + 1)
            return [pts([A, B, C, D]), pts([B, C, cc_, b]), pts([D, C, cc_, dd])]

        flat, full, up = faces(0), faces(h), faces(h + lift)
        begin = .5 + c * .04
        p = .03 + c / max(n - 1, 1) * .8
        kt = f"0;{p:.3f};{p + .06:.3f};{p + .13:.3f};1"
        g = []
        for i, (shift, f0, f1, f2) in enumerate(zip((0, -12, -21), flat, full, up)):
            col = f"hsl({hue:.0f},72%,{max(lt + shift, 6)}%)"
            flash = (f'<animate attributeName="fill" values="{col};{col};hsl({hue:.0f},100%,{min(lt + 38, 92)}%);{col};{col}" keyTimes="{kt}" dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>' if i == 0 else "")
            g.append(f'<polygon points="{f0}" fill="{col}">'
                     f'<animate attributeName="points" from="{f0}" to="{f1}" begin="{begin:.2f}s" dur=".7s" fill="freeze"/>'
                     f'<animate attributeName="points" values="{f1};{f1};{f2};{f1};{f1}" keyTimes="{kt}" dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>{flash}</polygon>')
        o.append("".join(g))
        if date == d["peak"]["date"]:
            peak_xy = (P(c + .5, r + .5, h), begin)

    # best day marker
    if peak_xy and d["peak"]["contributionCount"]:
        (px, py), b = peak_xy
        day = dt.date.fromisoformat(d["peak"]["date"]).strftime("%d %b %Y").lstrip("0")
        left = px > 600
        lx = px - 190 if left else px + 30
        ly = py - 62
        inner = (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="26" fill="url(#halo)"><animate attributeName="r" values="18;34;18" dur="2s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{ACCENT}"/>'
                 f'<path d="M{px:.1f} {py:.1f} L{lx + (160 if left else 0):.1f} {ly + 24:.1f}" stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="3 3"/>'
                 f'<rect x="{lx:.1f}" y="{ly:.1f}" width="160" height="48" rx="10" fill="#0f0f16" stroke="{ACCENT}" stroke-opacity=".6"/>'
                 f'<text x="{lx + 12:.1f}" y="{ly + 20:.1f}" {MONO} font-size="12" fill="{ACCENT}">peak · {day}</text>'
                 f'<text x="{lx + 12:.1f}" y="{ly + 39:.1f}" {FONT} font-size="15" font-weight="700" fill="#fff">{d["peak"]["contributionCount"]} contributions</text>')
        o.append(appear(inner, b + 1.4, 8))

    # headline
    o.append(f'<text x="44" y="56" {MONO} font-size="15" fill="{ACCENT}">~/code-city   ·   SIMULATED ACTIVITY</text>')
    o.append(countup(44, 108, d["total"], .4, 46, "#ffffff"))
    o.append(appear(f'<text x="44" y="136" {FONT} font-size="17" fill="#a9adc6">simulated contributions · {d["active"]} active days</text>', 1.2, 6))

    # stat tiles
    tiles = [("Active days", d["active"], "of 365 days"), ("Peak day", mx, "contributions"),
             ("Best streak", d["streak"], "days in a row"), ("Full weeks", d["full"], "7 active days"),
             ("Daily average", round(d["total"]/365), "contributions"), ("Fish food", 365-d["active"], "empty days")]
    x0, y0, tw, th, gap = 870, 92, 142, 84, 12
    for i, (label, val, sub) in enumerate(tiles):
        x, y = x0 + (i % 2) * (tw + gap), y0 + (i // 2) * (th + gap)
        b = 1.0 + i * .15
        inner = (f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="14" fill="#ffffff" fill-opacity=".06" stroke="#ffffff" stroke-opacity=".12"/>'
                 f'<text x="{x + 14}" y="{y + 24}" {FONT} font-size="13" fill="#a9adc6">{label}</text>'
                 f'<text x="{x + 14}" y="{y + 74}" {MONO} font-size="10.5" fill="#6d7190">{sub}</text>')
        o.append(appear(inner, b))
        o.append(countup(x + 14, y + 57, val, b + .3, 28, ACCENT if i < 2 else "#ffffff"))

    # levels: donut that draws itself, then turns slowly
    total = sum(v[0] for _, v in d["groups"]) or 1
    top = d["groups"][:5]
    rest = total - sum(v[0] for _, v in top)
    parts = [(nm, v[0], v[1]) for nm, v in top] + ([("Other", rest, "#5b6078")] if rest > 0 else [])
    cx, cy, R = 930, 560, 56
    circ = 2 * math.pi * R
    o.append(appear(f'<text x="{x0}" y="{cy - 88}" {FONT} font-size="15" font-weight="700" fill="#ffffff">Activity levels</text>'
                    f'<text x="{x0 + 296}" y="{cy - 88}" {MONO} font-size="10.5" fill="#6d7190" text-anchor="end">by day</text>', 2.0, 6))
    seg, acc = [], 0.0
    for i, (nm, size, color) in enumerate(parts):
        ln = size / total * circ
        b = 2.2 + i * .18
        seg.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" stroke-width="18" stroke-dasharray="0 {circ:.1f}" stroke-dashoffset="{-acc:.1f}">'
                   f'<animate attributeName="stroke-dasharray" from="0 {circ:.1f}" to="{max(ln - 2, .5):.1f} {circ:.1f}" begin="{b:.2f}s" dur=".6s" fill="freeze"/></circle>')
        acc += ln
        ly = cy - 62 + i * 24
        o.append(appear(f'<circle cx="{x0 + 132}" cy="{ly - 4}" r="5" fill="{color}"/>'
                        f'<text x="{x0 + 144}" y="{ly}" {FONT} font-size="13.5" fill="#e8e8ef">{html.escape(nm)}</text>'
                        f'<text x="{x0 + 296}" y="{ly}" {MONO} font-size="12.5" fill="#a9adc6" text-anchor="end">{size / total * 100:.1f}%</text>', b, 4))
    o.append(f'<g transform="rotate(-90 {cx} {cy})"><g>{"".join(seg)}'
             f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="40s" begin="3.5s" repeatCount="indefinite"/></g></g>')
    o.append(f'<text x="{cx}" y="{cy + 6}" {FONT} font-size="17" font-weight="800" fill="#fff" text-anchor="middle">{len(d["groups"])}</text>'
             f'<text x="{cx}" y="{cy + 22}" {FONT} font-size="10" fill="#a9adc6" text-anchor="middle">levels</text>')

    o.append(f'<text x="44" y="{H - 28}" {MONO} font-size="11" fill="#6d7190">simulated calendar · one building per day · updated {dt.date.today():%d %b %Y}</text>')
    o.append("</svg>")
    return "".join(o)


