#!/usr/bin/env python3
"""Tactile Industrial Synth SVG suite for yassertij (GitSkins synth-hardware theme, rewritten with real data)."""
import json
import math
import os
import re
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

USER = "yassertij"
NAME = "TIJANI Yasser"
INITIALS = "YT"
# Hand-written cards, shown first. Any other public repo gets a card from its GitHub description, language and topics.
CARDS = [
    dict(repo="ai-DOC-Lesson-review", slug="docuai", title="DOCUAI", color="accent",
         desc=["Turns course documents into verifiable", "knowledge: RAG chat with citations,", "exercises, FSRS flashcards, planner."],
         stack="FASTAPI · NEXT.JS · PGVECTOR"),
    dict(repo="AstroTerra", slug="astroterra", title="AstroTerra", color="secondary",
         desc=["Compares Mars, Moon and Earth terrain", "using NASA elevation data for", "topographic analog assessment."],
         stack="PYTHON · NASA DEM · GEO"),
    dict(repo="human-x-3d", slug="humanx", title="HUMAN-X 3D", color="tertiary",
         desc=["Interactive 3D anatomy: 2,483 parts,", "muscles that move, a beating heart,", "a microscope and a quiz."],
         stack="NEXT.JS · THREE.JS · TYPESCRIPT"),
]
# Repos that never get a card. A fork, an archive or a repo without a description gets none either.
HIDDEN = {USER, "TIJANI_latifaa_project_c"}
KNOBS = [("DATA", "accent", 200), ("WEB", "secondary", 150), ("C/ALGO", "tertiary", 110), ("AI/RAG", "highlight", 170)]

PAL = {
    "light": dict(bg="#EFECE6", surface="#FAF8F4", ink="#141517", sub="#44474D", muted="#6E727A",
                  border="#1C1E22", borderSoft="#CFCBC2", accent="#FF5200", accentFg="#FFFFFF",
                  secondary="#0088CC", tertiary="#1E9E63", highlight="#D49B00",
                  patternBg="#E3DFD6", patternFg="#B8B3A8", oled="#111317"),
    "dark": dict(bg="#121316", surface="#1A1C21", ink="#F3F2EE", sub="#B5B8C0", muted="#7D818C",
                 border="#363A44", borderSoft="#252830", accent="#FF6B2B", accentFg="#121316",
                 secondary="#38BDF8", tertiary="#34D399", highlight="#FACC15",
                 patternBg="#0D0E11", patternFg="#2A2E38", oled="#0A0B0E"),
}
OLED = dict(grid="#1E222C", green="#34D399", blue="#38BDF8", orange="#FF6B2B", yellow="#FACC15")
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
SANS = "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def svg(w, h, body, extra_css="", title=""):
    css = f".m{{font-family:{MONO}}}.s{{font-family:{SANS}}}{extra_css}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{title}"><title>{title}</title><style>{css}</style>{body}</svg>')


def hexpts(cx, cy, r, rot=30):
    return " ".join(f"{cx + r * math.cos(math.radians(rot + 60 * i)):.2f},{cy + r * math.sin(math.radians(rot + 60 * i)):.2f}"
                    for i in range(6))


def screw(cx, cy, p, r=5.2):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["surface"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<polygon points="{hexpts(cx, cy, r * 0.5)}" fill="{p["patternFg"]}" stroke="{p["border"]}" stroke-width="0.6"/>')


def chassis(w, h, p, fill="bg", rx=10, pad=17, r=5.2):
    return (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{p[fill]}" stroke="{p["border"]}"/>'
            f'<rect x="4.5" y="4.5" width="{w - 9}" height="{h - 9}" rx="{rx - 3}" fill="none" stroke="{p["borderSoft"]}"/>'
            f'<line x1="{rx}" y1="2" x2="{w - rx}" y2="2" stroke="#FFFFFF" stroke-opacity="0.25"/>'
            + "".join(screw(x, y, p, r) for x, y in [(pad, pad), (w - pad, pad), (pad, h - pad), (w - pad, h - pad)]))


def knob(cx, cy, r, color, ang, label, p, sub=""):
    out = []
    for i in range(9):  # 270° scale
        a = math.radians(135 + i * 270 / 8)
        out.append(f'<line x1="{cx + (r + 3) * math.cos(a):.2f}" y1="{cy + (r + 3) * math.sin(a):.2f}" '
                   f'x2="{cx + (r + 7) * math.cos(a):.2f}" y2="{cy + (r + 7) * math.sin(a):.2f}" stroke="{p["muted"]}" stroke-width="1"/>')
    a = math.radians(135 + ang)
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p[color]}" stroke="{p["border"]}"/>'
               f'<circle cx="{cx}" cy="{cy}" r="{r - 5}" fill="none" stroke="#000" stroke-opacity="0.18"/>'
               f'<line x1="{cx}" y1="{cy}" x2="{cx + (r - 3) * math.cos(a):.2f}" y2="{cy + (r - 3) * math.sin(a):.2f}" '
               f'stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>'
               f'<text x="{cx}" y="{cy + r + 19}" text-anchor="middle" class="m" font-size="8.5" font-weight="700" fill="{p["ink"]}">{label}</text>')
    if sub:
        out.append(f'<text x="{cx}" y="{cy + r + 29}" text-anchor="middle" class="m" font-size="7" fill="{p["muted"]}">{sub}</text>')
    return "".join(out)


def mini_dial(cx, cy, r, color, ang, p):
    a = math.radians(135 + ang)
    arc_end = (cx + r * math.cos(a), cy + r * math.sin(a))
    s = (cx + r * math.cos(math.radians(135)), cy + r * math.sin(math.radians(135)))
    large = 1 if ang > 180 else 0
    arc = (f'<path d="M{s[0]:.2f},{s[1]:.2f} A{r},{r} 0 {large} 1 {arc_end[0]:.2f},{arc_end[1]:.2f}" fill="none" '
           f'stroke="{p[color]}" stroke-width="3" stroke-linecap="round"/>') if ang > 0 else ""
    e = (cx + r * math.cos(math.radians(45)), cy + r * math.sin(math.radians(45)))
    return (f'<path d="M{s[0]:.2f},{s[1]:.2f} A{r},{r} 0 1 1 {e[0]:.2f},{e[1]:.2f}" fill="none" stroke="{p["borderSoft"]}" stroke-width="3" stroke-linecap="round"/>'
            + arc + f'<circle cx="{cx}" cy="{cy}" r="{r - 6}" fill="{p["surface"]}" stroke="{p["border"]}" stroke-width="0.8"/>'
            f'<line x1="{cx}" y1="{cy}" x2="{cx + (r - 8) * math.cos(a):.2f}" y2="{cy + (r - 8) * math.sin(a):.2f}" stroke="{p["ink"]}" stroke-width="1.6" stroke-linecap="round"/>')


def jack(cx, cy, color, label, p):
    return (f'<polygon points="{hexpts(cx, cy, 9, 0)}" fill="{p["patternFg"]}" stroke="{p["border"]}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="{p["surface"]}" stroke="{p[color]}" stroke-width="1.6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="#0A0B0E"/>'
            f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" class="m" font-size="7.5" font-weight="700" fill="{p["sub"]}">{label}</text>')


def grill(cx, cy, R, p):
    dots, step = [], 7.4
    n = int(R // step)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = cx + i * step, cy + j * step
            if (x - cx) ** 2 + (y - cy) ** 2 <= (R - 4) ** 2:
                dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2"/>')
    return (f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{p["patternBg"]}" stroke="{p["border"]}"/>'
            f'<g fill="{p["patternFg"]}">{"".join(dots)}</g>')


def wave(x0, y0, width, period, amp, phase=0.0):
    pts = []
    for i in range(49):
        x = x0 + width * i / 48
        t = 2 * math.pi * ((x - x0) / period) + phase
        y = y0 - amp * (0.75 * math.sin(t) + 0.25 * math.sin(3 * t))
        pts.append(f"{'M' if i == 0 else 'L'}{x:.2f},{y:.2f}")
    return " ".join(pts)


ANIM_CSS = ("@media (prefers-reduced-motion: no-preference){@keyframes scroll{from{transform:translateX(0)}to{transform:translateX(-66px)}}.w1{animation:scroll 3.6s linear infinite}.w2{animation:scroll 5.4s linear infinite}}"
            "@media (prefers-reduced-motion: reduce){.w1,.w2{animation:none}}")


def build_hero(p, kpis):
    b = [chassis(846, 300, p)]
    # status bar
    b.append(f'<circle cx="40" cy="23.5" r="3.5" fill="{p["tertiary"]}"/>'
             f'<text x="52" y="27" class="m" font-size="10" font-weight="700" fill="{p["ink"]}" letter-spacing="1">OP-{INITIALS} // FIELD SYNTH · CH-01</text>'
             f'<rect x="542" y="14.5" width="116" height="17" rx="3" fill="{p["accent"]}"/>'
             f'<text x="600" y="26.5" text-anchor="middle" class="m" font-size="9" font-weight="700" fill="{p["accentFg"]}">ESSAOUIRA · MA</text>'
             f'<text x="808" y="27" text-anchor="end" class="m" font-size="9" fill="{p["muted"]}">EST-ESSAOUIRA / GI</text>'
             f'<line x1="30" y1="38.5" x2="816" y2="38.5" stroke="{p["borderSoft"]}"/>'
             f'<line x1="523.5" y1="48" x2="523.5" y2="278" stroke="{p["borderSoft"]}"/>')
    # identity
    b.append(f'<rect x="30" y="50" width="7" height="7" fill="{p["accent"]}"/>'
             f'<text x="44" y="57" class="m" font-size="9" fill="{p["sub"]}" letter-spacing="1.5">COMPUTER ENGINEERING STUDENT</text>'
             f'<text x="30" y="97" class="s" font-size="38" font-weight="800" fill="{p["ink"]}" letter-spacing="-1">{USER}</text>'
             f'<rect x="366" y="72" width="140" height="26" rx="4" fill="{p["surface"]}" stroke="{p["border"]}"/>'
             f'<text x="436" y="89" text-anchor="middle" class="m" font-size="10" font-weight="700" fill="{p["ink"]}">{NAME}</text>'
             f'<text x="30" y="119" class="s" font-size="12.5" fill="{p["sub"]}">Data analysis · Web development · Python &amp; C</text>')
    # OLED strip
    b.append(f'<rect x="30" y="132" width="476" height="44" rx="5" fill="{p["oled"]}" stroke="{p["border"]}"/>'
             f'<text x="42" y="150" class="m" font-size="9.5" fill="{OLED["green"]}">&gt; SYS.OK  PY::ACTIVE  RAG::ONLINE</text>'
             f'<text x="42" y="166" class="m" font-size="9.5" fill="{OLED["blue"]}">&gt; TRACK: DATA_ANALYST | WEB_DEV</text>')
    for i, hgt in enumerate([10, 18, 26, 14, 22, 30, 12, 20, 8, 16, 24]):
        col = OLED["green"] if hgt < 20 else (OLED["yellow"] if hgt < 28 else OLED["orange"])
        b.append(f'<rect x="{414 + i * 8}" y="{170 - hgt}" width="5" height="{hgt}" fill="{col}"/>')
    # KPI cells
    maxv = max(v for _, v in kpis) or 1
    cols = ["accent", "highlight", "tertiary", "secondary"]
    for (lab, val), x, c in zip(kpis, [30, 151, 272, 393], cols):
        b.append(f'<rect x="{x}" y="188" width="113" height="86" rx="5" fill="{p["surface"]}" stroke="{p["border"]}"/>'
                 f'<text x="{x + 10}" y="204" class="m" font-size="8.5" font-weight="700" fill="{p["muted"]}" letter-spacing="1">{lab}</text>'
                 f'<text x="{x + 10}" y="246" class="m" font-size="30" font-weight="800" fill="{p["ink"]}">{val}</text>'
                 + mini_dial(x + 86, 236, 16, c, 270 * val / maxv, p))
    # speaker
    b.append(grill(600, 108, 49, p) +
             f'<text x="600" y="176" text-anchor="middle" class="m" font-size="8" fill="{p["muted"]}" letter-spacing="1.5">MONITOR</text>')
    # oscilloscope
    b.append(f'<rect x="670" y="52" width="144" height="114" rx="5" fill="{p["oled"]}" stroke="{p["border"]}"/>'
             f'<text x="678" y="64" class="m" font-size="7.5" fill="{OLED["green"]}">OSC · 440Hz</text>'
             f'<clipPath id="osc"><rect x="675" y="70" width="134" height="90"/></clipPath>')
    grid = "".join(f'<line x1="{675 + i * 22.3:.1f}" y1="70" x2="{675 + i * 22.3:.1f}" y2="160" stroke="{OLED["grid"]}"/>' for i in range(7))
    grid += "".join(f'<line x1="675" y1="{70 + j * 22.5}" x2="809" y2="{70 + j * 22.5}" stroke="{OLED["grid"]}"/>' for j in range(5))
    b.append(f'<g clip-path="url(#osc)">{grid}'
             f'<path class="w2" d="{wave(675, 109, 134 + 66, 66, 12, 1.2)}" fill="none" stroke="{OLED["blue"]}" stroke-width="1.2" stroke-opacity="0.7"/>'
             f'<path class="w1" d="{wave(675, 109, 134 + 66, 66, 19)}" fill="none" stroke="{OLED["green"]}" stroke-width="1.8"/></g>')
    # knobs
    b.append(f'<rect x="538" y="188" width="276" height="86" rx="5" fill="{p["surface"]}" stroke="{p["border"]}"/>')
    for (lab, c, ang), cx in zip(KNOBS, [574, 642, 710, 778]):
        b.append(knob(cx, 224, 18, c, ang, lab, p))
    return svg(846, 300, "".join(b), ANIM_CSS, f"{USER} — Tactile Industrial Synth profile hero")


def build_button(btn, p):
    w = max(136, int(len(btn["text"]) * 6.8 + 34 + 34))
    fill = p[btn["col"]] if btn["primary"] else p["surface"]
    fg = p["accentFg"] if btn["primary"] else p["ink"]
    body = (f'<rect x="0.5" y="2.5" width="{w - 1}" height="27" rx="5" fill="{p["border"]}"/>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="26" rx="5" fill="{fill}" stroke="{p["border"]}"/>'
            f'<circle cx="12" cy="13.5" r="3" fill="{p["tertiary"] if btn["primary"] else p[btn["col"]]}"/>'
            f'<text x="22" y="17.5" class="m" font-size="9" font-weight="700" fill="{fg}" fill-opacity="0.75">[{btn["ch"]}]</text>'
            f'<text x="60" y="17.5" class="m" font-size="10" font-weight="700" fill="{fg}" letter-spacing="0.5">{btn["text"]}</text>')
    return svg(w, 30, body, title=btn["text"])


def build_section(code, title, right, p):
    stripes = "".join(f'<line x1="40" y1="{8 + i * 3}" x2="806" y2="{8 + i * 3}" stroke="#FFFFFF" stroke-opacity="0.06"/>' for i in range(9))
    body = (f'<rect x="0.5" y="0.5" width="845" height="39" rx="4" fill="{p["patternBg"]}" stroke="{p["border"]}"/>{stripes}'
            + screw(14, 20, p, 4.5) + screw(832, 20, p, 4.5) +
            "".join(f'<circle cx="{34 + i * 11}" cy="20" r="3" fill="{p[c]}"/>' for i, c in enumerate(["accent", "highlight", "tertiary"])) +
            f'<text x="76" y="24" class="m" font-size="9" font-weight="700" fill="{p["muted"]}" letter-spacing="1.5">{code}</text>'
            f'<text x="150" y="24.5" class="m" font-size="12" font-weight="800" fill="{p["ink"]}" letter-spacing="2">{title}</text>'
            f'<text x="812" y="24" text-anchor="end" class="m" font-size="9" fill="{p["muted"]}">{right}</text>')
    return svg(846, 40, body, title=title)


def build_card(c, p):
    col = c["color"]
    b = [chassis(417, 196, p, "surface", 8, 12, 4.2),
         f'<rect x="24" y="22" width="5" height="40" rx="1" fill="{p[col]}"/>',
         f'<text x="38" y="36" class="m" font-size="8.5" fill="{p["muted"]}" letter-spacing="1.5">MODULE · {c["slug"].upper()[:24]}</text>',
         f'<text x="38" y="60" class="s" font-size="21" font-weight="800" fill="{p["ink"]}">{c["title"]}</text>']
    for i, line in enumerate(c["desc"]):
        b.append(f'<text x="24" y="{90 + i * 16}" class="s" font-size="12" fill="{p["sub"]}">{line}</text>')
    b.append(jack(300, 44, col, "IN", p) + jack(340, 44, "tertiary", "OUT", p) + mini_dial(381, 44, 14, col, 200, p))
    b.append(f'<line x1="24" y1="152" x2="393" y2="152" stroke="{p["borderSoft"]}"/>'
             f'<text x="24" y="172" class="m" font-size="9" font-weight="700" fill="{p["muted"]}" letter-spacing="1">{c["stack"]}</text>'
             f'<text x="393" y="172" text-anchor="end" class="m" font-size="9" font-weight="700" fill="{p[col]}">{c["stat"]}</text>')
    return svg(417, 196, "".join(b), title=c["title"])


def fetch_repos():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    # shortcut: the first 100 repos, follow the pages beyond that
    url = f"https://api.github.com/users/{USER}/repos?per_page=100&sort=created"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def auto_card(repo, color):
    lines = textwrap.wrap(repo["description"], 38)
    if len(lines) > 3:
        lines = [*lines[:2], lines[2][:37] + "…"]
    tags = [t.upper().replace("-", " ") for t in [repo["language"], *repo["topics"]] if t and len(t) < 14]
    title = re.sub(r"[-_]+", " ", repo["name"])
    title = title if len(title) <= 20 else title[:19] + "…"
    return dict(repo=repo["name"], slug=re.sub(r"[^a-z0-9]+", "-", repo["name"].lower()).strip("-"),
                title=title, color=color, desc=[escape(x) for x in lines], stack=escape(" · ".join(list(dict.fromkeys(tags))[:3])))


def cards_of(repos):
    by_name = {r["name"]: r for r in repos}
    known = {c["repo"] for c in CARDS} | HIDDEN
    colors = ["highlight", "accent", "secondary", "tertiary"]
    new = [r for r in repos if r["name"] not in known and r["description"] and not r["fork"] and not r["archived"]]
    cards = [dict(c) for c in CARDS if c["repo"] in by_name] + [auto_card(r, colors[i % 4]) for i, r in enumerate(new)]
    for c in cards:
        c["stat"] = f"★ {by_name[c['repo']]['stargazers_count']}"
    return cards


def picture(kind, c, size):
    return (f'<a href="https://github.com/{USER}/{c["repo"]}"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{kind}-{c["slug"]}-dark.svg">'
            f'<img src="./assets/{kind}-{c["slug"]}-light.svg" {size} alt="{c["title"]}"></picture></a>')


def between(text, name, lines):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    head, rest = text.split(start)
    return head + start + "\n" + "\n".join(lines) + "\n" + end + rest.split(end)[1]


def main(repos):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    cards = cards_of(repos)
    kpis = [("REPOS", len(repos)), ("STARS", sum(r["stargazers_count"] for r in repos)),
            ("LIVE", sum(bool(r["homepage"]) for r in repos)), ("STACK", len({r["language"] for r in repos if r["language"]}))]
    buttons = [dict(slug="github", ch="CH.1", text=f"GITHUB / {USER.upper()}", col="accent", primary=True)]
    buttons += [dict(slug=c["slug"], ch=f"CH.{i}", text=c["title"].upper(), col=c["color"], primary=False) for i, c in enumerate(cards, 2)]
    files = {}
    for mode, p in PAL.items():
        files[f"hero-{mode}.svg"] = build_hero(p, kpis)
        files[f"sec-work-{mode}.svg"] = build_section("PATCH 01", "FLAGSHIP MODULES", f"{len(cards)} UNITS", p)
        files[f"sec-activity-{mode}.svg"] = build_section("PATCH 02", "SIGNAL ACTIVITY", "CONTRIB · GRAPH", p)
        for btn in buttons:
            files[f"btn-{btn['slug']}-{mode}.svg"] = build_button(btn, p)
        for c in cards:
            files[f"card-{c['slug']}-{mode}.svg"] = build_card(c, p)
    for data in files.values():
        ET.fromstring(data)  # strict XML validation, before anything is written
    for name, data in files.items():
        with open(os.path.join(root, "assets", name), "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
    readme = os.path.join(root, "README.md")
    with open(readme, encoding="utf-8") as f:
        text = f.read()
    text = between(text, "buttons", [picture("btn", c, 'height="30"') for c in cards])
    text = between(text, "cards", [picture("card", c, 'width="49%"') for c in cards])
    with open(readme, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"wrote {len(files)} svgs, {len(cards)} cards")


if __name__ == "__main__":
    main(fetch_repos())
