#!/usr/bin/env python3
"""Build the nvtwork site into ./dist from data/tools.json.

Standard library only. Usage:  python3 build.py
"""
import datetime
import html
import json
import math
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE_URL = "https://www.nvtwork.example"  # change to your real domain
SITE_NAME = "nvtwork"
TODAY = datetime.date.today().isoformat()
YEAR = datetime.date.today().year
FORM_ACTION = "https://formspree.io/f/your-form-id"  # replace with your form endpoint

REQUIRED = ["slug", "name", "category", "summary", "use_when", "who", "details",
            "version", "status", "example", "install", "usage", "demo", "changelog"]

NAV = [("Tools", "/tools/"), ("About", "/about/"), ("Contact", "/contact/")]
PAGES = []  # sitemap entries (directory-style URLs only)

HEAD_THEME = ('<script>(function(){try{var t=localStorage.getItem("nvt-theme");'
              'if(t)document.documentElement.dataset.theme=t;}catch(e){}})();</script>')

LOGO = ('<svg class="logo" width="30" height="22" viewBox="0 0 30 22" aria-hidden="true" focusable="false">'
        '<path d="M5 11 L15 5 L25 11 L15 17 Z" fill="none" stroke="currentColor" stroke-width="1.5"/>'
        '<circle cx="5" cy="11" r="2.8" fill="var(--accent)"/>'
        '<circle cx="15" cy="5" r="2.2" fill="currentColor"/>'
        '<circle cx="25" cy="11" r="2.2" fill="currentColor"/>'
        '<circle cx="15" cy="17" r="2.2" fill="currentColor"/></svg>')

NODES = [(40, 60), (140, 110), (260, 60), (90, 190), (230, 190), (160, 30)]
EDGES = [(0, 1), (1, 2), (1, 3), (2, 4), (3, 4), (0, 5), (5, 2)]


def esc(value):
    return html.escape(str(value), quote=True)


def load_tools():
    tools = json.loads((ROOT / "data" / "tools.json").read_text(encoding="utf-8"))
    seen = set()
    for tool in tools:
        missing = [key for key in REQUIRED if key not in tool]
        if missing:
            raise SystemExit(f"{tool.get('slug', '?')}: missing fields {missing}")
        if tool["slug"] in seen:
            raise SystemExit(f"duplicate slug: {tool['slug']}")
        seen.add(tool["slug"])
    return tools


TOOLS = load_tools()


# ---------- shared pieces ----------

def hero_svg():
    lines = "".join(
        f'<line x1="{NODES[a][0]}" y1="{NODES[a][1]}" x2="{NODES[b][0]}" y2="{NODES[b][1]}"/>'
        for a, b in EDGES)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="4"/>' for x, y in NODES)
    sx, sy = NODES[4]
    return ('<svg class="net" viewBox="0 0 320 240" aria-hidden="true" focusable="false">'
            f'<g class="edges">{lines}</g><g class="nodes">{dots}'
            f'<circle class="status" cx="{sx}" cy="{sy}" r="6"/></g></svg>')


# Unused: text-art note experiment, kept out of the hero.
# Hero art: a beamed pair of eighth notes drawn as text characters.
# Shapes are in grid units. ("ellipse", cx, cy, rx, ry) or ("seg", x1, y1, x2, y2, half_thickness).
ART_W, ART_H = 46, 40
ART_SHAPES = [
    ("ellipse", 10.0, 31.0, 5.6, 4.2),   # left note head
    ("ellipse", 34.0, 27.0, 5.6, 4.2),   # right note head
    ("seg", 14.6, 30.0, 14.6, 6.0, 2.4), # left stem
    ("seg", 38.6, 26.0, 38.6, 2.0, 2.4), # right stem
    ("seg", 14.6, 7.5, 38.6, 2.8, 2.6),  # main beam
    ("seg", 14.6, 11.5, 38.6, 6.8, 1.4), # second beam
]


def _art_depth(x, y):
    """How far inside the strokes a cell is. Zero or less means empty."""
    best = 0.0
    for shape in ART_SHAPES:
        if shape[0] == "ellipse":
            _, cx, cy, rx, ry = shape
            r = math.hypot((x - cx) / rx, (y - cy) / ry)
            best = max(best, (1.15 - r) * 4.0)
        else:
            _, x1, y1, x2, y2, half = shape
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
            dist = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            best = max(best, half + 0.5 - dist)
    return best


def _art_cell(x, y):
    depth = _art_depth(x, y)
    if depth <= 0:
        return None, False
    noise = ((x * 73856093) ^ (y * 19349663)) % 1000 / 1000
    if depth >= 2.2:
        ch = "#"
    elif depth >= 1.4:
        ch = "0"
    elif depth >= 0.7:
        ch = "+"
    else:
        if noise < 0.45:  # thin the outer edge so it reads as text, not a solid shape
            return None, False
        ch = "."
    hot = depth >= 1.4 and ((x * 31 + y * 17) % 11 == 0)
    return ch, hot


def note_art():
    rows = []
    for y in range(ART_H):
        cells = []
        for x in range(ART_W):
            ch, hot = _art_cell(x, y)
            if ch is None:
                cells.append(" ")
            else:
                cls = ' class="hot"' if hot else ""
                cells.append(f"<span{cls}>{esc(ch)}</span>")
        rows.append("".join(cells))
    return ('<pre class="art" aria-hidden="true">' + "\n".join(rows) + "</pre>")


def nav_html(active):
    items = []
    for label, href in NAV:
        current = ' aria-current="page"' if active.startswith(href) else ""
        items.append(f'<li><a href="{href}"{current}>{label}</a></li>')
    return "".join(items)


def tag_html(category):
    return f'<span class="tag">{esc(category)}</span>'


def code_block(label, text):
    return ('<figure class="code"><figcaption><span class="mono">' + esc(label) + '</span>'
            '<button type="button" class="copy">Copy</button></figcaption>'
            '<pre tabindex="0"><code>' + esc(text) + '</code></pre></figure>')


def demo_block(text):
    return ('<figure class="demo"><figcaption><span class="mono">Example output</span></figcaption>'
            '<pre tabindex="0"><code>' + esc(text) + '</code></pre></figure>')


def tool_card(tool):
    slug = esc(tool["slug"])
    return (
        f'<article class="card" data-cat="{esc(tool["category"])}">'
        f'<div class="card-top">{tag_html(tool["category"])}'
        f'<span class="mono small">v{esc(tool["version"])}</span></div>'
        f'<h3><a href="/tools/{slug}/">{esc(tool["name"])}</a></h3>'
        f'<p class="summary">{esc(tool["summary"])}</p>'
        f'<p class="use"><strong>Use this when…</strong> {esc(tool["use_when"])}</p>'
        f'<p class="card-link"><a href="/tools/{slug}/">Read the docs <span aria-hidden="true">→</span></a></p>'
        '</article>'
    )


def layout(path, title, desc, body, robots=""):
    url = SITE_URL + path
    canonical = "" if robots else f'<link rel="canonical" href="{esc(url)}">'
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{HEAD_THEME}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
{canonical}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(url)}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
<script src="/assets/app.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="/">{LOGO}<span class="mono">nvtwork</span></a>
    <nav aria-label="Main"><ul>{nav_html(path)}</ul></nav>
    <button type="button" class="theme-toggle" aria-pressed="false" hidden>Dark mode</button>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>nvtwork builds small, documented tools for people who run networks. <a href="/contact/">Get in touch</a>.</p>
    <p class="mono small">&copy; {YEAR} nvtwork</p>
  </div>
</footer>
</body>
</html>
'''
    if path.endswith("/"):
        target = DIST / path.lstrip("/") / "index.html"
        PAGES.append(path)
    else:
        target = DIST / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")


# ---------- pages ----------

def home():
    featured = TOOLS[:3]
    cards = "".join(tool_card(t) for t in featured)
    body = f'''
<section class="hero">
  <div>
    <p class="eyebrow"><span class="dot" aria-hidden="true"></span><span class="mono">{len(TOOLS)} tools · all documented</span></p>
    <h1>Small tools for people who run networks.</h1>
    <p class="lead">Our mission: solve one network problem at a time, with tools you can read, trust, and run.</p>
    <p class="cta-row">
      <a class="btn" href="/tools/">Browse the tools</a>
      <a class="btn btn-ghost" href="/contact/">Request a tool</a>
    </p>
  </div>
  {hero_svg()}
</section>

<section class="section" aria-labelledby="featured-h">
  <h2 id="featured-h">Featured tools</h2>
  <div class="grid">{cards}</div>
  <p><a href="/tools/">See all tools →</a></p>
</section>

<section class="section" aria-labelledby="how-h">
  <h2 id="how-h">How we work</h2>
  <ol class="steps">
    <li><h3>Start with a real problem</h3><p>Every tool begins with a task someone repeats by hand. If we can't name the task, we don't build the tool.</p></li>
    <li><h3>Build the smallest useful thing</h3><p>One job, done well, with sensible defaults and no setup beyond install.</p></li>
    <li><h3>Document before release</h3><p>No tool ships without usage steps, a worked example, and a changelog.</p></li>
  </ol>
</section>

<section class="section" aria-labelledby="cta-h">
  <h2 id="cta-h">Have a task we should automate?</h2>
  <p>Tell us what you check by hand every week. Send us the one you repeat most.</p>
  <p><a class="btn" href="/contact/">Send a tool request</a></p>
</section>'''
    layout("/", "nvtwork: practical tools for network work",
           "nvtwork builds small, documented tools for monitoring, configuration checks, and diagnostics.",
           body)


def tools_index():
    cats = sorted({t["category"] for t in TOOLS})
    chips = ['<button type="button" class="chip" aria-pressed="true" data-filter="all">All</button>']
    for cat in cats:
        chips.append(f'<button type="button" class="chip" aria-pressed="false" data-filter="{esc(cat)}">{esc(cat)}</button>')
    cards = "".join(tool_card(t) for t in TOOLS)
    body = f'''
<header class="page-head">
  <p class="eyebrow mono">Tools</p>
  <h1>Everything we make</h1>
  <p class="lead">Filter by what you are doing. Every tool has a page with install steps, an example, and a changelog.</p>
</header>
<div class="filters" role="group" aria-label="Filter tools by category" hidden>{"".join(chips)}</div>
<p class="mono small" role="status" aria-live="polite" id="count">Showing {len(TOOLS)} of {len(TOOLS)} tools</p>
<div class="grid" id="tool-grid">{cards}</div>'''
    layout("/tools/", "Tools | nvtwork",
           "Every nvtwork tool, filterable by category: monitoring, configuration, and diagnostics.", body)


def tool_page(tool):
    usage = "".join(
        '<div class="usage-item"><dt><code>' + esc(u["command"]) + '</code></dt>'
        '<dd>' + esc(u["description"]) + '</dd></div>'
        for u in tool["usage"])
    install = "".join(code_block(f"Step {i}", cmd) for i, cmd in enumerate(tool["install"], 1))
    entries = []
    for c in tool["changelog"]:
        items = "".join(f"<li>{esc(x)}</li>" for x in c["changes"])
        entries.append(
            f'<li><span class="mono">v{esc(c["version"])}</span>'
            f'<time datetime="{esc(c["date"])}">{esc(c["date"])}</time>'
            f'<ul>{items}</ul></li>')
    changelog = "".join(entries)
    body = f'''
<p class="crumbs"><a href="/tools/">Tools</a> / <span class="mono">{esc(tool["name"])}</span></p>
<header class="page-head">
  <p class="eyebrow">{tag_html(tool["category"])}</p>
  <h1 class="mono">{esc(tool["name"])}</h1>
  <p class="lead">{esc(tool["summary"])}</p>
  <p class="meta-row small"><span class="status-pill"><span class="dot" aria-hidden="true"></span>{esc(tool["status"])}</span><span class="mono">v{esc(tool["version"])}</span></p>
</header>
<p class="callout"><strong>Use this when…</strong> {esc(tool["use_when"])}</p>

<section class="section" aria-labelledby="what-h">
  <h2 id="what-h">What it does</h2>
  <p>{esc(tool["details"])}</p>
  <h2>Who it's for</h2>
  <p>{esc(tool["who"])}</p>
  {('<p><a href="' + esc(tool["homepage"]) + '">Project site →</a></p>') if tool.get("homepage") else ""}
</section>

<section class="section" aria-labelledby="example-h">
  <h2 id="example-h">Example</h2>
  {code_block("Run this", tool["example"])}
  <h2>Demo</h2>
  {demo_block(tool["demo"])}
</section>

<section class="section" aria-labelledby="install-h">
  <h2 id="install-h">Install</h2>
  {install}
</section>

<section class="section" aria-labelledby="usage-h">
  <h2 id="usage-h">Usage</h2>
  <dl class="usage">{usage}</dl>
</section>

<section class="section" aria-labelledby="log-h">
  <h2 id="log-h">Changelog</h2>
  <ol class="changelog">{changelog}</ol>
</section>

<p><a href="/tools/">← All tools</a></p>'''
    layout(f"/tools/{tool['slug']}/", f"{tool['name']} | nvtwork",
           tool["summary"], body)


def about():
    principles = [
        ("Useful over flashy", "We build for a task you already do. If a tool doesn't save time or settle a doubt, it doesn't ship."),
        ("Open where possible", "Source, issues, and roadmaps are public unless a tool depends on something we cannot share."),
        ("Documented always", "Each tool has install steps, a worked example, and a changelog before it goes out."),
    ]
    cards = "".join(
        f'<article class="card"><h3>{esc(title)}</h3><p>{esc(text)}</p></article>'
        for title, text in principles)
    history = [
        ("2026", "nvtwork starts with three small tools: a port checker, a config differ, and a ping tool."),
        ("Next", "We are writing the docs format and the request process you can see on this site."),
    ]
    timeline = "".join(
        f'<li><span class="mono">{esc(when)}</span><p>{esc(what)}</p></li>' for when, what in history)
    body = f'''
<header class="page-head">
  <p class="eyebrow mono">About</p>
  <h1>Who we are</h1>
  <p class="lead">nvtwork is a small studio. We make tools for the people who keep networks, servers, and home labs running.</p>
</header>
<section class="section" aria-labelledby="principles-h">
  <h2 id="principles-h">Our principles</h2>
  <div class="grid">{cards}</div>
</section>
<section class="section" aria-labelledby="history-h">
  <h2 id="history-h">A brief history</h2>
  <ol class="timeline">{timeline}</ol>
</section>'''
    layout("/about/", "About | nvtwork",
           "Who nvtwork is, what we believe about useful and documented tools, and how we started.", body)


def contact():
    tool_links = "".join(
        f'<li><a href="/tools/{esc(t["slug"])}/">{esc(t["name"])}</a></li>' for t in TOOLS)
    body = f'''
<header class="page-head">
  <p class="eyebrow mono">Contact</p>
  <h1>Get in touch</h1>
  <p class="lead">Questions, bug reports, and tool requests all go through the form. We reply by email.</p>
</header>
<div class="two-col">
  <form class="form" action="{FORM_ACTION}" method="post">
    <div class="field">
      <label for="f-name">Name</label>
      <input id="f-name" name="name" autocomplete="name">
    </div>
    <div class="field">
      <label for="f-email">Email <span class="muted">(required)</span></label>
      <input id="f-email" name="email" type="email" required autocomplete="email">
    </div>
    <div class="field">
      <label for="f-type">What is this about?</label>
      <select id="f-type" name="type">
        <option>Question</option>
        <option>Bug report</option>
        <option>Tool request</option>
      </select>
    </div>
    <div class="field">
      <label for="f-msg">Message <span class="muted">(required)</span></label>
      <textarea id="f-msg" name="message" rows="6" required></textarea>
    </div>
    <div class="hp" aria-hidden="true">
      <label>Leave this field empty <input name="_gotcha" tabindex="-1" autocomplete="off"></label>
    </div>
    <p><button class="btn" type="submit">Send message</button></p>
  </form>

  <aside class="side" aria-labelledby="community-h">
    <h2 id="community-h">Community</h2>
    <ul class="plain">
      <li><a href="https://github.com/nvtwork">Repositories on GitHub</a></li>
      <li><a href="https://github.com/nvtwork/nvtwork/discussions">Discussions</a></li>
      <li><a href="https://github.com/nvtwork/nvtwork/issues/new">Open an issue</a></li>
    </ul>
    <h2>Tools</h2>
    <ul class="plain">{tool_links}</ul>
  </aside>
</div>'''
    layout("/contact/", "Contact | nvtwork",
           "Contact nvtwork with questions, bug reports, or tool requests, or find us on GitHub.", body)


def not_found():
    links = "".join(
        f'<li><a href="/tools/{esc(t["slug"])}/">{esc(t["name"])}</a></li>' for t in TOOLS)
    body = f'''
<section class="notfound">
  <p class="eyebrow mono">404</p>
  <h1>That page isn't on the network.</h1>
  <p class="lead">The link may be old or the address may have a typo. Try one of these instead.</p>
  <div class="grid">
    <a class="card" href="/"><h3>Home</h3><p>What we make and how we work.</p></a>
    <a class="card" href="/tools/"><h3>Tools</h3><p>Everything we make, filterable by category.</p></a>
    <a class="card" href="/about/"><h3>About</h3><p>Our principles and short history.</p></a>
    <a class="card" href="/contact/"><h3>Contact</h3><p>Questions, bug reports, and tool requests.</p></a>
  </div>
  <h2>Jump to a tool</h2>
  <ul class="plain">{links}</ul>
</section>'''
    layout("/404.html", "Page not found | nvtwork",
           "This page does not exist. Links to the main sections and every tool.", body,
           robots='<meta name="robots" content="noindex">')


def write_sitemap():
    urls = "".join(
        f"<url><loc>{esc(SITE_URL + p)}</loc><lastmod>{TODAY}</lastmod></url>" for p in PAGES)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>\n",
        encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    home()
    tools_index()
    for tool in TOOLS:
        tool_page(tool)
    about()
    contact()
    not_found()
    write_sitemap()
    print(f"Built {len(PAGES)} pages from {len(TOOLS)} tools into {DIST}")


if __name__ == "__main__":
    main()
