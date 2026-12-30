"""Draw the homepage skyline and write it into index.html.

    python3 tools/gen_hero_scene.py

The Gateway Arch, the Old Courthouse beneath it and downtown St. Louis at night,
seen across the Mississippi. Output is deterministic (fixed seed) and replaces
whatever sits between the two hero-scene comments in index.html, so rerun it
after any change here.

The Arch is the real curve, not an approximation: a weighted catenary whose
centroid follows  y = 693.8597 - 68.7672 cosh(0.0100333 x)  feet, carrying a
triangular section that tapers from 54 ft a side at the ground to 17 ft at the
top.

The drawing is 2400 x 300 and anchored bottom-centre with "slice", so narrow
screens see the Arch and wide ones see the whole city. Keep anything that
matters on a phone between x 990 and 1410.
"""
import math
import os
import random
import re

W, H = 2400, 300
GROUND = 252
CX = 1200
FT = 236 / 630.0          # drawing units per foot of Arch
rng = random.Random(1965)  # the year the Arch was completed

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
PAGE = os.path.join(SITE, "index.html")
START, END = "<!-- hero-scene:start -->", "<!-- hero-scene:end -->"

FAR, MID, NEAR, SHORE = "#132a58", "#0b1d47", "#071639", "#040d25"
GOLD, GOLD_SOFT = "#c9a04a", "#d8b465"


def n(v):
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s


def poly(points):
    return "M" + "L".join("%s %s" % (n(x), n(y)) for x, y in points) + "Z"


# ---- The Arch --------------------------------------------------------------
HALF_SPAN, TOP = 299.2239, 625.0925


def centroid(x):
    return 693.8597 - 68.7672 * math.cosh(0.0100333 * x)


def section_depth(y):
    area = 125.1406 + (1262.6651 - 125.1406) * (TOP - y) / TOP
    side = math.sqrt(4 * area / math.sqrt(3))
    return side * math.sqrt(3) / 2


def arch_edge(offset, steps=30):
    """Points along the Arch, `offset` section-depths outside the centroid."""
    pts = []
    reach = math.sinh(0.0100333 * HALF_SPAN)
    for i in range(-steps, steps + 1):
        x = math.asinh(i / steps * reach) / 0.0100333
        y = centroid(x)
        slope = -68.7672 * 0.0100333 * math.sinh(0.0100333 * x)
        length = math.hypot(slope, 1)
        d = offset * section_depth(y)
        pts.append((CX + (x - slope / length * d) * FT, GROUND - (y + d / length) * FT))
    return pts


def arch():
    outer, inner = arch_edge(1 / 3), arch_edge(-2 / 3)
    ridge, middle = arch_edge(-0.22), arch_edge(-1 / 6)
    half = len(middle) // 2
    left, right = middle[:half + 1], middle[half:][::-1]
    length = sum(math.dist(a, b) for a, b in zip(left, left[1:]))
    line = "M" + "L".join("%s %s" % (n(x), n(y)) for x, y in left) + \
           "M" + "L".join("%s %s" % (n(x), n(y)) for x, y in right)
    return {
        "body": poly(outer + inner[::-1]),
        "shade": poly(ridge + inner[::-1]),
        "line": line,
        "dash": int(math.ceil(length)) + 12,      # padded so the tip fully clears
    }


# ---- Buildings -------------------------------------------------------------
def tower(x, w, h, roof="flat"):
    """Outline of one building standing on the ground line."""
    r, t = x + w, GROUND - h
    if roof == "hip":           # One Metropolitan Square
        return [(x, GROUND), (x, t + 24), (x + w * .24, t), (r - w * .24, t), (r, t + 24), (r, GROUND)]
    if roof == "step":          # One AT&T Center
        a, b = w * .16, w * .32
        return [(x, GROUND), (x, t + 26), (x + a, t + 26), (x + a, t + 12), (x + b, t + 12), (x + b, t),
                (r - b, t), (r - b, t + 12), (r - a, t + 12), (r - a, t + 26), (r, t + 26), (r, GROUND)]
    if roof == "vault":         # Eagleton Courthouse
        arc = [(x + w / 2 - math.cos(k / 10 * math.pi) * w / 2, t + 17 - math.sin(k / 10 * math.pi) * 17)
               for k in range(11)]
        return [(x, GROUND)] + arc + [(r, GROUND)]
    if roof == "pyramid":       # Civil Courts Building
        a = w * .1
        return [(x, GROUND), (x, t + 40), (x + a, t + 40), (x + a, t + 24), (x + w / 2 - 3, t + 2), (x + w / 2, t - 6),
                (x + w / 2 + 3, t + 2), (r - a, t + 24), (r - a, t + 40), (r, t + 40), (r, GROUND)]
    if roof == "mast":
        m = x + w * .62
        return [(x, GROUND), (x, t), (m - 1, t), (m - .5, t - 26), (m + .5, t - 26), (m + 1, t), (r, t), (r, GROUND)]
    if roof == "slant":
        return [(x, GROUND), (x, t + 15), (r, t), (r, GROUND)]
    return [(x, GROUND), (x, t), (r, t), (r, GROUND)]


TOP_MARGIN = {"hip": 30, "step": 32, "vault": 22, "pyramid": 46, "slant": 20, "mast": 9, "flat": 9}


def windows(x, w, h, roof, chance, pitch=(6.4, 8.4)):
    """Lit windows as short vertical strokes, far lighter than rectangles."""
    cols = max(2, int((w - 5) // pitch[0]))
    x0 = x + (w - (cols - 1) * pitch[0]) / 2
    y = GROUND - h + TOP_MARGIN[roof]
    out = []
    while y < GROUND - 26:
        for c in range(cols):
            if rng.random() < chance:
                out.append("M%s %sv3.4" % (n(x0 + c * pitch[0]), n(y)))
        y += pitch[1]
    return out


# (x, width, height, roof) for the downtown core
DOWNTOWN = [
    (470, 44, 58, "flat"), (522, 58, 84, "flat"), (590, 40, 118, "mast"), (640, 66, 70, "flat"),
    (716, 52, 160, "vault"), (778, 40, 98, "slant"), (828, 62, 76, "flat"), (900, 46, 142, "step"),
    (956, 30, 88, "flat"), (992, 58, 176, "hip"), (1056, 24, 84, "flat"),
    (1322, 32, 104, "flat"), (1360, 48, 156, "step"), (1416, 54, 82, "flat"), (1480, 46, 136, "pyramid"),
    (1536, 36, 92, "slant"), (1580, 50, 124, "mast"), (1640, 64, 68, "flat"), (1714, 40, 102, "flat"),
    (1764, 60, 60, "flat"), (1834, 46, 78, "slant"), (1890, 56, 48, "flat"),
]


def row(x, stop, widths, heights, gap=(-4, 8), skip=()):
    out = []
    while x < stop:
        w = rng.uniform(*widths)
        h = rng.uniform(*heights)
        if not any(x + w > a and x < b for a, b in skip):
            out.append((round(x, 1), round(w, 1), round(h, 1), rng.choice(["flat", "flat", "flat", "slant"])))
        x += w + rng.uniform(*gap)
    return out


def courthouse():
    """The Old Courthouse, centred under the Arch."""
    g, cx = GROUND, CX
    body = [
        poly([(cx - 62, g), (cx - 62, g - 25), (cx + 62, g - 25), (cx + 62, g)]),              # wings
        poly([(cx - 23, g), (cx - 23, g - 31), (cx, g - 41), (cx + 23, g - 31), (cx + 23, g)]),  # portico
        poly([(cx - 17, g - 30), (cx - 17, g - 53), (cx + 17, g - 53), (cx + 17, g - 30)]),      # drum
        "M%s %sC%s %s %s %s %s %sS%s %s %s %sZ" % (cx - 15, g - 53, cx - 15, g - 68, cx - 6, g - 74, cx, g - 74,
                                                  cx + 15, g - 68, cx + 15, g - 53),           # dome
        poly([(cx - 3, g - 73), (cx - 3, g - 81), (cx, g - 85), (cx + 3, g - 81), (cx + 3, g - 73)]),
        "M%s %sh1v-13h-1z" % (cx - .5, g - 84),
    ]
    columns = ["M%s %sv19" % (n(cx - 17 + 6.8 * i), g - 28) for i in range(6)]
    columns += ["M%s %sv11" % (n(cx - 13 + 5.2 * i), g - 48) for i in range(6)]
    lit = ["M%s %sv5" % (n(cx + s * (29 + 6.4 * i)), g - 19) for s in (-1, 1) for i in range(5)]
    trim = "M%s %sh124M%s %sL%s %sL%s %sM%s %sh38" % (
        cx - 62, g - 25, cx - 24, g - 31, cx, g - 41.5, cx + 24, g - 31, cx - 19, g - 53)
    return "".join(body), "".join(columns), "".join(lit), trim


def trees(x, stop, size, lift=0, skip=()):
    """A bank of rounded crowns along the shore."""
    d = []
    while x < stop:
        r = rng.uniform(*size)
        if not any(a < x < b for a, b in skip):
            d.append("M%s %sa%s %s 0 1 1 %s 0z" % (n(x - r), n(GROUND - lift - r * .45), n(r), n(r * .92), n(2 * r)))
        x += r * rng.uniform(1.05, 1.5)
    return "".join(d)


def bridge(x, spans, span=148, deck=226):
    """The Eads Bridge, running off to the right of the Arch grounds."""
    ribs, posts = [], []
    for i in range(spans):
        a, b = x + i * span, x + (i + 1) * span
        ribs.append("M%s %sQ%s %s %s %s" % (n(a + 6), 262, n((a + b) / 2), 206, n(b - 6), 262))
        for k in range(1, 12):
            t = k / 12.0
            px = a + 6 + (span - 12) * t
            py = (1 - t) ** 2 * 262 + 2 * (1 - t) * t * 206 + t ** 2 * 262
            posts.append("M%s %sV%s" % (n(px), deck, n(py)))
    piers = "".join(poly([(x + i * span - 6, 276), (x + i * span - 5, deck - 5), (x + i * span + 5, deck - 5),
                          (x + i * span + 6, 276)]) for i in range(spans + 1))
    road, edge = ("M%s %sH%s" % (n(x - 46), n(y), n(x + spans * span)) for y in (deck, deck - 2.5))
    return "".join(ribs), "".join(posts), piers, road, edge


def scene():
    a = arch()
    grounds = [(1078, 1322)]

    far = row(250, 2150, (26, 58), (44, 92), skip=[(1112, 1288)]) + \
        [(1112, 26, 78, "flat"), (1140, 20, 58, "flat"), (1240, 24, 64, "slant"), (1266, 24, 86, "flat")]
    low = row(-10, 480, (34, 74), (16, 44)) + row(1930, 2410, (34, 74), (16, 44)) + \
        row(470, 1940, (30, 62), (22, 46), skip=grounds)

    lights_dim, lights = [], []
    for b in far:
        lights_dim += windows(*b, chance=0.13)
    for b in DOWNTOWN:
        for win in windows(*b, chance=0.34):
            (lights if rng.random() < 0.62 else lights_dim).append(win)
    for x, w, h, roof in low:
        lights_dim += windows(x, w, h + 14, "flat", 0.2)

    ch_body, ch_columns, ch_lit, ch_trim = courthouse()
    ribs, posts, piers, road, road_edge = bridge(1640, 6)

    lamps, streaks, ripples = [], [], []
    for x in range(24, W, 48):
        lamps.append("M%s %sh.01" % (x, GROUND + 1))
        streaks.append("M%s %sv%s" % (x, GROUND + 7, n(rng.uniform(10, 26))))
    for _ in range(150):
        y = GROUND + 8 + 38 * rng.random() ** 0.8
        ripples.append("M%s %sh%s" % (n(rng.uniform(0, W)), n(y), n(rng.uniform(10, 46) * (0.6 + (y - GROUND) / 50))))
    sheen = []
    for leg in (1091, 1309):
        for k in range(8):
            y = GROUND + 6 + k * 5.2
            half = 7.5 + rng.uniform(-2.5, 3)
            sheen.append("M%s %sh%s" % (n(leg - half + rng.uniform(-3, 3)), n(y), n(2 * half)))

    def outline(blocks):
        return "".join(poly(tower(*b)) for b in blocks)

    return """<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" focusable="false">
        <defs>
          <linearGradient id="arch-gold" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#ecd49a"/><stop offset=".45" stop-color="{GOLD_SOFT}"/><stop offset="1" stop-color="#b8903c"/>
          </linearGradient>
          <linearGradient id="river" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#0d2150"/><stop offset="1" stop-color="{SHORE}"/>
          </linearGradient>
          <mask id="arch-mask" maskUnits="userSpaceOnUse" x="1040" y="0" width="320" height="{H}">
            <path class="arch-reveal" d="{line}" fill="none" stroke="#fff" stroke-width="30" stroke-dasharray="{dash}"/>
          </mask>
        </defs>
        <path fill="{FAR}" d="{far}"/>
        <path fill="{MID}" d="{mid}"/>
        <g class="scene-lights" fill="none" stroke-width="2.3">
          <path stroke="{GOLD}" stroke-opacity=".5" d="{lights_dim}"/>
          <path stroke="{GOLD_SOFT}" stroke-opacity=".95" d="{lights}"/>
        </g>
        <path fill="{NEAR}" d="{low}"/>
        <path fill="#1d3869" d="{ch_body}"/>
        <path fill="none" stroke="{GOLD_SOFT}" stroke-width="1" stroke-opacity=".75" d="{ch_trim}"/>
        <path fill="none" stroke="#8fa0c4" stroke-width="1.3" stroke-opacity=".6" d="{ch_columns}"/>
        <path class="scene-lights" fill="none" stroke="{GOLD_SOFT}" stroke-width="2.4" d="{ch_lit}"/>
        <g mask="url(#arch-mask)">
          <path fill="url(#arch-gold)" d="{body}"/>
          <path fill="#7d601f" fill-opacity=".5" d="{shade}"/>
        </g>
        <path fill="{NEAR}" d="{trees_back}"/>
        <path fill="{SHORE}" d="{trees_front}"/>
        <path fill="url(#river)" d="M0 {GROUND}H{W}V{H}H0Z"/>
        <path fill="none" stroke="#8fa0c4" stroke-opacity=".16" stroke-width="1" d="{ripples}"/>
        <path fill="none" stroke="{GOLD_SOFT}" stroke-opacity=".34" stroke-width="2" d="{sheen}"/>
        <path fill="none" stroke="{GOLD}" stroke-opacity=".4" stroke-width="1" d="M0 {GROUND}H{W}"/>
        <g fill="none">
          <path stroke="{NEAR}" stroke-width="5" d="{ribs}"/>
          <path stroke="{NEAR}" stroke-width="1.6" d="{posts}"/>
          <path stroke="{SHORE}" stroke-width="5" d="{road}"/>
          <path stroke="{GOLD}" stroke-opacity=".5" stroke-width="1" d="{road_edge}"/>
        </g>
        <path fill="{SHORE}" d="{piers}"/>
        <g class="scene-lights" fill="none" stroke="{GOLD_SOFT}">
          <path stroke-width="1.4" stroke-opacity=".3" d="{streaks}"/>
          <path stroke-width="3.2" stroke-linecap="round" d="{lamps}"/>
        </g>
      </svg>""".format(
        W=W, H=H, GROUND=GROUND, FAR=FAR, MID=MID, NEAR=NEAR, SHORE=SHORE, GOLD=GOLD, GOLD_SOFT=GOLD_SOFT,
        body=a["body"], shade=a["shade"], line=a["line"], dash=a["dash"],
        far=outline(far), mid=outline(DOWNTOWN), low=outline(low),
        lights="".join(lights), lights_dim="".join(lights_dim),
        ch_body=ch_body, ch_columns=ch_columns, ch_lit=ch_lit, ch_trim=ch_trim,
        trees_back=trees(-10, 2410, (8, 13), lift=3, skip=[(1150, 1250)]),
        trees_front=trees(-10, 2410, (6, 10), skip=[(1166, 1234)]),
        ribs=ribs, posts=posts, piers=piers, road=road, road_edge=road_edge,
        lamps="".join(lamps), streaks="".join(streaks), ripples="".join(ripples), sheen="".join(sheen)), a["dash"]


if __name__ == "__main__":
    svg, dash = scene()
    with open(PAGE, encoding="utf-8") as fh:
        html = fh.read()
    html, hits = re.subn(re.escape(START) + ".*?" + re.escape(END),
                         lambda _: START + "\n      " + svg + "\n      " + END, html, flags=re.S)
    if hits != 1:
        raise SystemExit("gen_hero_scene.py: expected one hero-scene block in index.html, found %d" % hits)
    with open(PAGE, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote %.1f KB of skyline into index.html" % (len(svg) / 1024))
    print("arch dash length %d -- must match `arch-draw` in styles.css" % dash)
