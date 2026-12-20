#!/usr/bin/env python3
"""Builds assets/tiny-weaver.svg: a pixel-art spider pet card with an About section.

Usage:  GH_USER=ikrishnajha21 GITHUB_TOKEN=... python scripts/generate.py
        python scripts/generate.py --demo      (sample numbers, for previews)
"""
import datetime as dt, json, math, os, sys, urllib.request

USER = os.environ.get("GH_USER", "ikrishnajha21")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "tiny-weaver.svg")

# ---------------------------------------------------------------- data
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

def fetch_calendar():
    q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"l": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], LEVELS[d["contributionLevel"]], d["contributionCount"]) for d in w["contributionDays"]]
             for w in cal["weeks"]]
    return weeks, cal["totalContributions"]

def empty_calendar():
    today = dt.date.today()
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7) - dt.timedelta(weeks=52)  # a Sunday
    weeks = []
    for w in range(53):
        col = []
        for d in range(7):
            day = start + dt.timedelta(days=w*7 + d)
            if day <= today: col.append((day.isoformat(), 0, 0))
        weeks.append(col)
    return weeks, 0

def demo_calendar():
    import random
    random.seed(7)
    weeks, _ = empty_calendar()
    total = 0
    out = []
    for w, col in enumerate(weeks):
        busy = 0.15 + 0.5 * (w / 52)
        new = []
        for (d, _, _) in col:
            lvl = random.choice([1, 1, 2, 3, 4]) if random.random() < busy else 0
            n = lvl * random.randint(1, 3)
            total += n
            new.append((d, lvl, n))
        out.append(new)
    return out, total

if "--demo" in sys.argv:
    weeks, total = demo_calendar()
elif TOKEN:
    weeks, total = fetch_calendar()
else:
    weeks, total = empty_calendar()

all_days = [d for w in weeks for d in w]
week = sum(d[2] for d in all_days[-7:])
mood = "hyped" if week >= 20 else "happy" if week >= 5 else "chill" if week >= 1 else "napping"

# ---------------------------------------------------------------- repos
import html
LANG_COLORS = {"JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#9b6bdf", "Python": "#3572a5",
               "Java": "#e8820c", "C++": "#f34b7d", "TypeScript": "#3178c6", "Jupyter Notebook": "#da5b0b", "GDScript": "#4f7fb0"}

CACHE = os.path.join(os.path.dirname(__file__), "..", "assets", "repos-cache.json")

def fetch_repos():
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "tiny-weaver"}
    if TOKEN: hdr["Authorization"] = f"bearer {TOKEN}"
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed", headers=hdr)
    try:
        data = json.load(urllib.request.urlopen(req, timeout=30))
        slim = [{k: r.get(k) for k in ("name", "language", "pushed_at", "fork")} for r in data]
        with open(CACHE, "w") as f: json.dump(slim, f, indent=1)
    except Exception:
        try:                                   # rate-limited or offline: use the last good response
            data = json.load(open(CACHE))
        except Exception:
            return []
    return [r for r in data if not r.get("fork") and r["name"].lower() != USER.lower()]

def ago(iso):
    days = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    if days <= 0: return "pushed today"
    if days == 1: return "pushed 1 day ago"
    if days < 60: return f"pushed {days} days ago"
    return f"pushed {days // 30} months ago"

repos = fetch_repos()
repos.sort(key=lambda r: r["pushed_at"], reverse=True)
latest = repos[:3]
lang_count = {}
for r in repos:
    if r.get("language"): lang_count[r["language"]] = lang_count.get(r["language"], 0) + 1

# ---------------------------------------------------------------- sprite
C = dict(o="#14103a", b="#ffa31a", d="#e8820c", e="#ffffff", p="#14103a", k="#ff6b8b", a="#ff3355")
CELL = 8
HALF = [
 "............",
 "........oooo",
 "......oobbaa",
 ".....obbbbbb",
 "....obbbbbbb",
 "....oboooooo",
 "....oboeeeeo",
 "....oboeppeo",
 "....oboeppeo",
 "....oboeeeeo",
 "....oboooooo",
 "....obbkbboo",
 "...obbbbbbbb",
 "..obbbbbbbbb",
 "..obbbbbbbbb",
 "..obbbdddddd",
 "...obbdddddd",
 "....oobbbbbb",
 "......oooooo",
]
for r in HALF: assert len(r) == 12, r
OFF = 6

def sprite_rects():
    out = []
    for y, half in enumerate(HALF):
        row = half + half[::-1]
        x = 0
        while x < 24:
            ch = row[x]
            if ch == ".": x += 1; continue
            run = x
            while run < 24 and row[run] == ch: run += 1
            out.append(f'<rect x="{(x+OFF)*CELL}" y="{y*CELL}" width="{(run-x)*CELL}" height="{CELL}" fill="{C[ch]}"/>')
            x = run
    return "\n".join(out)

LEGS_A = [[(9,6),(8,5),(7,4),(6,4),(5,5)], [(9,9),(8,8),(7,8),(6,8),(5,9)],
          [(8,12),(7,12),(6,13),(5,14)],   [(7,15),(6,16),(5,17),(4,18)]]
def legs(dy_up, dy_dn):
    out = []
    for i, leg in enumerate(LEGS_A):
        dy = dy_up if i % 2 == 0 else dy_dn
        for (c, r) in leg:
            for cc in (c, 35 - c):
                out.append(f'<rect x="{cc*CELL}" y="{(r+dy)*CELL}" width="{CELL}" height="{CELL}" fill="#d9c7c9"/>')
    return "\n".join(out)

def eyelids():
    out = []
    for c0 in (13, 19):
        out.append(f'<rect x="{c0*CELL}" y="{6*CELL}" width="{4*CELL}" height="{4*CELL}" fill="{C["b"]}"/>')
        out.append(f'<rect x="{c0*CELL}" y="{9*CELL}" width="{4*CELL}" height="2" fill="{C["o"]}"/>')
    return "\n".join(out)

def stair_line(x0, y0, x1, y1, step=6, fill="#8a1f2e"):
    n = int(max(abs(x1-x0), abs(y1-y0)) // step)
    cells = set()
    for i in range(n+1):
        t = i / max(n, 1)
        cells.add((round((x0+(x1-x0)*t)/step)*step, round((y0+(y1-y0)*t)/step)*step))
    return "".join(f'<rect x="{x}" y="{y}" width="{step}" height="{step}" fill="{fill}"/>' for x, y in cells)

def corner_web(cx, cy, sx, sy):
    out = []
    rays = [0, 22, 45, 68, 90]
    R = 170
    for a in rays:
        out.append(stair_line(cx, cy, cx + sx*R*math.cos(math.radians(a)), cy + sy*R*math.sin(math.radians(a))))
    for r in (55, 110, 165):
        pts = [(cx + sx*r*math.cos(math.radians(a)), cy + sy*r*math.sin(math.radians(a))) for a in rays]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            out.append(stair_line(xa, ya, xb, yb, fill="#6a1824"))
    return "".join(out)

def bubble(x, y, w, h, c=8):
    pts = [(x+c,y),(x+w-c,y),(x+w-c,y+c),(x+w,y+c),(x+w,y+h-c),(x+w-c,y+h-c),(x+w-c,y+h),
           (x+c,y+h),(x+c,y+h-c),(x,y+h-c),(x,y+c),(x+c,y+c)]
    return " ".join(f"{a},{b}" for a, b in pts)

# ---------------------------------------------------------------- layout
W, H = 1140, 914
BX, BY, BW, BH = 360, 112, 336, 150
SX, SY, SW, SH = 36, 64, 672, 300
AX, AY = 196, SY
MONO = "JetBrains Mono,Consolas,Menlo,monospace"
SANS = "Segoe UI,Helvetica,Arial,sans-serif"

def t(x, y, text, size=19, fill="#f6eaec", weight="", style="", anchor="start"):
    w = f' font-weight="{weight}"' if weight else ""
    st = f' font-style="{style}"' if style else ""
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{SANS}" font-size="{size}"{w}{st} fill="{fill}">'
            f'{text.replace("&", "&amp;")}</text>\n')

# ---- about panel (compact, two columns)
PY = 396
about_svg = f'''<rect x="40" y="{PY}" width="1060" height="212" rx="16" fill="#12070a" stroke="#3a0f16" stroke-width="2"/>
<rect x="40" y="{PY+16}" width="5" height="180" fill="#e11d3f"/>
<g transform="translate(70,{PY+22})"><polygon points="7,0 14,7 7,14 0,7" fill="#ff3355"/>
<text x="26" y="12" font-family="{MONO}" font-size="14" font-weight="700" letter-spacing="4" fill="#ff3355">A LITTLE ABOUT ME</text></g>
<rect x="618" y="{PY+60}" width="2" height="128" fill="#3a0f16"/>
'''
about_svg += t(70, PY+84,  "Was supposed to figure life out.", 19, "#f6eaec", "600")
about_svg += t(70, PY+112, "Somehow ended up in engineering instead.", 19, "#f6eaec", "600")
about_svg += t(70, PY+150, "Now I'm trying to understand things,", 17, "#c9aeb2")
about_svg += t(70, PY+173, "build things, break things, fix them,", 17, "#c9aeb2")
about_svg += t(70, PY+196, "and occasionally pretend I know what I'm doing.", 17, "#c9aeb2")
about_svg += f'''<rect x="652" y="{PY+66}" width="416" height="40" rx="10" fill="#2a0a10" stroke="#e11d3f" stroke-width="2"/>
'''
about_svg += t(860, PY+93,  "Learning. Building. Failing. Repeating.", 18, "#ff3355", "700", "", "middle")
about_svg += t(860, PY+141, "No perfect plan. Just progress.", 18, "#f6eaec", "", "italic", "middle")
about_svg += t(860, PY+178, "Still figuring it out.", 18, "#f6eaec", "700", "", "middle")
about_svg += f'<rect x="796" y="{PY+188}" width="128" height="3" fill="#e11d3f"/>\n'

# ---- contribution graph
GY = 630
LV = ["#2a0d12", "#5c1220", "#9b1a2e", "#d6102f", "#ff3355"]
PITCH, CS = 19, 15
GX, GTOP = 66, GY + 72
graph = f'''<rect x="40" y="{GY}" width="1060" height="{H-GY-26}" rx="16" fill="#12070a" stroke="#3a0f16" stroke-width="2"/>
<g transform="translate(70,{GY+22})"><polygon points="7,0 14,7 7,14 0,7" fill="#ff3355"/>
<text x="26" y="12" font-family="{MONO}" font-size="14" font-weight="700" letter-spacing="4" fill="#ff3355">CONTRIBUTIONS</text></g>
<text x="1072" y="{GY+34}" text-anchor="end" font-family="{MONO}" font-size="14" fill="#b08a90">{total} in the last year</text>
'''
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
prev = None
for i, col in enumerate(weeks):
    if not col: continue
    m = int(col[0][0][5:7])
    if m != prev and i <= 50:
        graph += f'<text x="{GX+i*PITCH}" y="{GTOP-10}" font-family="{MONO}" font-size="12" fill="#8f6a70">{MONTHS[m-1]}</text>\n'
    prev = m
pulse = 0
for i, col in enumerate(weeks):
    for j, (d, lvl, n) in enumerate(col):
        x, y = GX + i*PITCH, GTOP + j*PITCH
        if lvl == 4:
            pulse += 1
            graph += (f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="3" fill="{LV[4]}">'
                      f'<animate attributeName="opacity" values="1;.55;1" dur="3s" begin="{(pulse*0.37)%3:.2f}s" repeatCount="indefinite"/></rect>\n')
        else:
            graph += f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="3" fill="{LV[lvl]}"/>\n'
LY = GTOP + 7*PITCH + 14
graph += f'<text x="932" y="{LY+12}" text-anchor="end" font-family="{MONO}" font-size="12" fill="#8f6a70">less</text>\n'
for k in range(5):
    graph += f'<rect x="{942+k*19}" y="{LY}" width="{CS}" height="{CS}" rx="3" fill="{LV[k]}"/>\n'
graph += f'<text x="1046" y="{LY+12}" font-family="{MONO}" font-size="12" fill="#8f6a70">more</text>\n'

# ---- right column: latest builds + languages
RX = 744
right_svg = f'<text x="{RX}" y="86" font-family="{MONO}" font-size="15" font-weight="700" letter-spacing="2" fill="#ff3355">LATEST BUILDS</text>\n'
if not latest:
    right_svg += t(RX, 124, "no public repos yet", 18, "#b08a90")
for i, r in enumerate(latest):
    y = 124 + i * 52
    name = r["name"] if len(r["name"]) <= 24 else r["name"][:23] + "…"
    col = LANG_COLORS.get(r.get("language"), "#b08a90")
    right_svg += f'<rect x="{RX}" y="{y-13}" width="12" height="12" fill="{col}"/>\n'
    right_svg += f'<text x="{RX+24}" y="{y}" font-family="{MONO}" font-size="18" font-weight="700" fill="#f6eaec">{html.escape(name)}</text>\n'
    sub = f'{r.get("language") or "code"} · {ago(r["pushed_at"])}'
    right_svg += f'<text x="{RX+24}" y="{y+20}" font-family="{MONO}" font-size="13" fill="#b08a90">{html.escape(sub)}</text>\n'

right_svg += f'<text x="{RX}" y="288" font-family="{MONO}" font-size="15" font-weight="700" letter-spacing="2" fill="#ff3355">TOP LANGUAGES</text>\n'
BARW, BARY = 346, 302
tot = sum(lang_count.values())
if tot:
    x = RX
    items = sorted(lang_count.items(), key=lambda kv: -kv[1])[:4]
    for name, n in items:
        w = max(8, round(BARW * n / tot))
        right_svg += f'<rect x="{x}" y="{BARY}" width="{max(w-3,4)}" height="12" fill="{LANG_COLORS.get(name, "#b08a90")}"/>\n'
        x += w
    for k, (name, n) in enumerate(items):
        label = f"{name} {round(100*n/tot)}%"
        lx, ly = RX + (k % 2) * 175, BARY + 36 + (k // 2) * 20
        right_svg += f'<rect x="{lx}" y="{ly-9}" width="9" height="9" fill="{LANG_COLORS.get(name, "#b08a90")}"/>\n'
        right_svg += f'<text x="{lx+15}" y="{ly}" font-family="{MONO}" font-size="13" fill="#b08a90">{html.escape(label)}</text>\n'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Tiny Weaver, a pixel spider pet. A little about me: Was supposed to figure life out. Somehow ended up in engineering instead. Now I'm trying to understand things, build things, break things, fix them, and occasionally pretend I know what I'm doing. Learning. Building. Failing. Repeating. No perfect plan. Just progress. Still figuring it out. Below: my GitHub contribution graph.">
<defs>
<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><rect x="6" y="6" width="3" height="3" fill="#4a141c"/></pattern>
<clipPath id="scene"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}"/></clipPath>
</defs>
<rect x="8" y="8" width="{W-16}" height="{H-16}" rx="26" fill="#0d0508" stroke="#3a0f16" stroke-width="2"/>
<text x="40" y="44" font-family="{MONO}" font-size="16" font-weight="700" letter-spacing="3" fill="#ff3355">TINY WEAVER</text>

<rect x="{SX-4}" y="{SY-4}" width="{SW+8}" height="{SH+8}" fill="#3a0f16"/>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="#240810"/>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="url(#dots)"/>
<g clip-path="url(#scene)">
<g opacity=".9" transform="translate({SX},{SY})">{corner_web(0,0,1,1)}</g>
<g opacity=".9" transform="translate({SX+SW},{SY+SH})">{corner_web(0,0,-1,-1)}</g>

<g transform="translate({AX},{AY})">
 <g>
  <animateTransform attributeName="transform" type="rotate" values="-8 0 0;8 0 0;-8 0 0" keyTimes="0;.5;1" dur="3.6s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>
  <rect x="-2" y="0" width="4" height="96" fill="#f0d9dc"/>
  <g transform="translate({-18*CELL},{96-CELL})">
   <g>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.2s" repeatCount="indefinite"/>
    <g>{legs(0,0)}<animate attributeName="opacity" values="1;0" keyTimes="0;.5" dur=".8s" calcMode="discrete" repeatCount="indefinite"/></g>
    <g opacity="0">{legs(1,-1)}<animate attributeName="opacity" values="0;1" keyTimes="0;.5" dur=".8s" calcMode="discrete" repeatCount="indefinite"/></g>
    {sprite_rects()}
    <g opacity="0">{eyelids()}<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;.94;.95;.98;1" dur="4s" repeatCount="indefinite" calcMode="discrete"/></g>
   </g>
  </g>
 </g>
</g>
</g>

<polygon points="{BX+12},{BY+BH-56} {BX-26},{BY+BH-14} {BX+12},{BY+BH-30}" fill="#fff" stroke="#12060a" stroke-width="4"/>
<polygon points="{bubble(BX+6,BY+6,BW,BH)}" fill="#4a0d18"/>
<polygon points="{bubble(BX,BY,BW,BH)}" fill="#fff" stroke="#12060a" stroke-width="4"/>
<rect x="{BX-2}" y="{BY+BH-52}" width="8" height="34" fill="#fff"/>
<text x="{BX+26}" y="{BY+64}" font-family="{MONO}" font-size="30" font-weight="700" fill="#14080b">hi, i'm <tspan fill="#d6102f">krishna</tspan></text>
<text x="{BX+26}" y="{BY+112}" font-family="{MONO}" font-size="30" font-weight="700" fill="#14080b">eng student</text>

{right_svg}{about_svg}{graph}</svg>'''
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(svg)
print(f"wrote {os.path.abspath(OUT)} | week={week} mood={mood}")
