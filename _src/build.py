"""Wrap page bodies (pages/<name>.html) in the shared header/footer and write to /srv/www/motilal.

Each body file starts with three comment lines:
<!-- title: ... -->
<!-- description: ... -->
<!-- nav: index|about|people|research|news-events|programs|careers|contact -->
The token {{GRAPH}} is replaced with the network-graph SVG.
"""
import hashlib, pathlib, re, sys, html as html_lib
from datetime import date
from pathlib import Path

HERE = pathlib.Path(__file__).parent
OUT = Path(__file__).resolve().parent.parent
GRAPH = (HERE / "graph.svg.txt").read_text().strip() if (HERE / "graph.svg.txt").exists() else ""

NAV = [
    ("index", "Home"),
    ("about", "About"),
    ("people", "People"),
    ("research", "Research"),
    ("news-events", "Events"),
    ("programs", "Programs"),
    ("careers", "Careers"),
    ("contact", "Contact"),
]

HEAD = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{description}">
<meta name="author" content="Motilal Oswal Centre for Capital Markets, IIT Bombay"><meta name="theme-color" content="#081a2e">
{extra}
<link rel="icon" href="motilal_images/web/favicon.png">
<link rel="stylesheet" href="assets/site.css">
{loader_head}<link rel="stylesheet" href="assets/portal.css">
<link rel="stylesheet" href="assets/moccm-v5.css">
<link rel="stylesheet" href="assets/moccm-v51.css">
<link rel="stylesheet" href="assets/moccm-finish.css?v=a0a4e14dfc">
<link rel="stylesheet" href="assets/moccm-nav-market.css">
<script src="assets/moccm-market-fit.js" defer></script>
</head><body class="page-{nav}">
{loader_body}<a class="skip" href="#main">Skip to content</a>
<header class="site-header is-dark"><div class="wrap">
<a class="brand" href="index.html" aria-label="MOCCM, IIT Bombay — home">
<img class="iitb" src="motilal_images/web/iitblogo.png" alt="IIT Bombay" width="240" height="234">
<span class="brand-divider" aria-hidden="true"></span>
<img class="moccm" src="motilal_images/web/moccm-logo-light.png" alt="MOCCM" width="640" height="247">
<span class="brand-fallback"><strong>MOCCM</strong><small>IIT BOMBAY</small></span></a>
<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav"><span class="bars" aria-hidden="true"></span>Menu</button>
<nav class="nav" id="site-nav" aria-label="Main"><ul>{navlinks}</ul></nav>
</div></header>
<div class="site-context"><div class="wrap"><span>Motilal Oswal Centre for Capital Markets</span><a href="contact.html">IIT Bombay · Mumbai <span aria-hidden="true">↗</span></a></div></div>
{announcement}
<main id="main">
"""
FOOT = """</main><footer class="site-footer"><div class="wrap">
<div><p class="eyebrow light">MOCCM / IIT Bombay</p><h2>Motilal Oswal Centre for Capital Markets</h2><p>Indian Institute of Technology Bombay<br>Academia-led. Research-driven. Industry-focused.</p></div>
<div><h3>Contact</h3><address>IIT Bombay, Powai, Mumbai – 400076<br><a href="mailto:office.ccm@iitb.ac.in">office.ccm@iitb.ac.in</a></address>
<div class="moccm-footer-logos" aria-label="Institutional logos"><img src="motilal_images/web/iitblogo.png" alt="IIT Bombay" width="240" height="234" loading="lazy"><img src="motilal_images/web/moccm-logo-light.png" alt="Motilal Oswal Centre for Capital Markets" width="640" height="247" loading="lazy"></div></div>
<nav aria-label="Footer"><h3>Explore</h3><ul>{footlinks}</ul></nav>
<p class="legal">© 2026 Motilal Oswal Centre for Capital Markets, IIT Bombay. All rights reserved.</p></div></footer>
<script src="assets/design.js" defer></script>{scripts}<script src="assets/portal.js" defer></script>
<script src="assets/moccm-v5.js" defer></script>
</body></html>
"""

# ---- Loader (pages with "<!-- loader: 1 -->"): covers the page until the intro animation is ready.
# The inline script shows it from first paint and guarantees it lifts: on the intro's signal, soon
# after page load if the intro script never started, or after 8 s whatever happens. Without
# JavaScript, with reduced motion, or with ?static there is no loader at all.
LOADER_HEAD = """  <script>
    (function () {
      var d = document.documentElement;
      if (matchMedia('(prefers-reduced-motion: reduce)').matches || /[?&]static\\b/.test(location.search)) return;
      // the intro is where this page begins: a reload starts at the top, not part-way through it
      // (Back/Forward still returns to where the visitor was)
      if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
      d.classList.add('is-loading');
      var finished = false, shown = 0, resolve;
      var ready = new Promise(function (r) { resolve = r; });
      function progress(p) { if (p > shown) { shown = p; d.style.setProperty('--load', p); } }
      function done() {
        if (finished) return;
        finished = true;
        progress(1);
        d.classList.remove('is-loading');
        d.classList.add('is-loaded');
        resolve();
      }
      window.__loader = { ready: ready, progress: progress, done: done };
      progress(0.12);
      // module scripts run before DOMContentLoaded, so if the intro hasn't started by then it never will
      document.addEventListener('DOMContentLoaded', function () {
        progress(0.3);
        if (!window.__introStarted) done();
      });
      setTimeout(done, 8000);
    })();
  </script>
"""


def loader_mark():
    """The MOCCM network (same nodes and edges as the hero graph), drawn by the loader."""
    nodes = [(20,600,8),(110,470,9),(210,500,8),(235,585,9),(320,380,10),(380,455,9),(470,520,9),(520,350,10),(600,410,9),(640,250,10),(730,300,9),(760,170,10),(880,70,14),(905,215,11)]
    edges = [(0,1),(0,2),(1,2),(1,3),(2,3),(2,4),(3,4),(4,5),(4,7),(5,6),(5,7),(6,7),(6,8),(7,8),(7,9),(8,9),(8,10),(9,10),(9,11),(10,12),(10,13),(11,12),(11,13),(12,13),(8,12)]
    gold = {9, 10, 11, 12, 13}
    out = ['<svg class="loader-mark" viewBox="-30 30 980 600" focusable="false">']
    for i, (a, b) in enumerate(edges):
        g = " g" if b in gold else ""
        out.append(f'<line class="e{g}" style="--d:{i}" pathLength="1" x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}"/>')
    for i, (x, y, r) in enumerate(nodes):
        d = min(k for k, (a, b) in enumerate(edges) if i in (a, b)) + 1
        g = " g" if i in gold else ""
        out.append(f'<circle class="n{g}" style="--d:{d}" cx="{x}" cy="{y}" r="{round(r * 2.2)}"/>')
    out.append("</svg>")
    return "".join(out)


LOADER_BODY = """<div class="loader" aria-hidden="true">
  {mark}
  <div class="loader-bar"><span></span></div>
  <p class="loader-name">Motilal Oswal Centre for Capital Markets</p>
</div>
"""


def stamp(path):
    """Short content hash so browsers fetch an asset again whenever it changes."""
    return hashlib.sha1((OUT / path).read_bytes()).hexdigest()[:8]


def build(name):
    src = (HERE / "pages" / f"{name}.html").read_text()
    meta = dict(re.findall(r"<!-- (\w+): (.*?) -->", src[:1500]))
    body = re.sub(r"\A(?:\s*<!-- \w+: .*? -->\s*)+", "", src).replace("{{GRAPH}}", GRAPH)
    if name == "index":
        event_src = (HERE / "pages" / "news-events.html").read_text()
        cards = []
        for card in re.findall(r'<a\b[^>]*class="event-card"[^>]*>.*?</a>', event_src, re.S):
            card = re.sub(r'<!--.*?-->', '', card, flags=re.S)
            event_date = re.search(r'data-event-date="([0-9-]+)"', card)
            if event_date:
                cards.append((event_date.group(1), card))
        today = date.today().isoformat()
        upcoming = sorted((d,c) for d,c in cards if d >= today)
        past = sorted(((d,c) for d,c in cards if d < today), reverse=True)
        body = body.replace("{{UPCOMING_CARDS}}", "\n".join(c for d,c in upcoming)).replace("{{PAST_CARDS}}", "\n".join(c for d,c in past))
    active = meta.get("nav", name)
    dropdowns = {
        "people": [
            ("Faculty", "people.html#faculty"),
            ("Staff", "people.html#team"),	
            ("Post Doctoral Researcher", "people.html#postdoctoral"),
            ("Students", "people.html#students", [
                ("PhD Students", "people.html#phd-students"),
            ]),
        ],
        "research": [
            ("Publications", "research.html#publications"),
            ("Projects", "research.html#projects", [
                ('Explainable Indic Principles Based Impact Investing Framework', 'project-impact-investing.html'),
                ('Beyond Human Fund Managers: An Agentic AI Approach to Mutual Funds in India', 'project-agentic-ai.html'),
            ]),
            ("Student research interests", "student-proposals.html"),
            ("Market Pulse", "market-pulse.html"),
        ],
        "news-events": [
    ("Upcoming Events", "news-events.html#upcoming-events", [
        ("Pensions Symposium", "pensions-symposium-2027.html"),
        ("ICFMCF 2027", "icfmcf-2027.html"),
    ]),  
    ("Past Events", "news-events.html#past-events", [
        ("Macro-Finance Forum", "inaugural-macro-finance-forum.html"),
        ("PhD workshop with Dr. Viral Acharya", "phd-workshop-viral-acharya.html"),
        ("Black box signal hunt 2026", "black-box-signal-hunt.html"),
        ("FinNext 2026", "finnext-2026.html"),
        ("Masterclass with Dr. Viral Acharya", "viral-acharya-masterclass.html"),
    ]),
],
        "programs": [
            ("UG Minor", "programs.html#ug-minor"),
            ("ePGD", "programs.html#epgd"),
            ("PhD", "programs.html#phd"),
            ("Certificate Programs", "programs.html#certificates"),
            ("The Labs", "programs.html#labs"),
        ],
    }

    def render_dropdown_item(label, href, children=None, depth=0):
        if not children:
            return (f'<li><a href="{href}">{label}</a></li>')
        menu_id = f'nav-{active}-{re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")}'
        nested = "\n".join(render_dropdown_item(*child, depth=depth + 1) for child in children)
        return (
            '<li class="has-dropdown">'
            f'<a href="{href}">{label}</a>'
            f'<button class="dropdown-trigger" type="button" aria-label="Toggle {label} submenu" '
            f'aria-expanded="false" aria-controls="{menu_id}"></button>'
            f'<ul class="dropdown-menu" id="{menu_id}" hidden>\n{nested}\n</ul>'
            '</li>'
        )

    nav_items = []
    for key, label in NAV:
        current = ' aria-current="page"' if key == active else ''
        if key in dropdowns:
            menu_id = f'nav-{key}-menu'
            children = "\n".join(render_dropdown_item(*item) for item in dropdowns[key])
            nav_items.append(
                f'<li class="has-dropdown">'
                f'<a href="{key}.html"{current}>{label}</a>'
                f'<button class="dropdown-trigger" type="button" aria-label="Toggle {label} submenu" '
                f'aria-expanded="false" aria-controls="{menu_id}"></button>'
                f'<ul class="dropdown-menu" id="{menu_id}" hidden>\n{children}\n</ul>'
                '</li>'
            )
        else:
            nav_items.append(f'<li><a href="{key}.html"{current}>{label}</a></li>')
    links = "\n".join(f'        {item}' for item in nav_items)
    foot = "\n".join(f'        <li><a href="{k}.html">{label}</a></li>' for k, label in NAV[1:])
    extra = meta.get("extra", "")
    extra = f"  {extra}\n" if extra else ""
    scripts = "".join(f'<script src="{s.strip()}" defer></script>\n' for s in meta.get("scripts", "").split(",") if s.strip())
    scripts += "".join(f'<script type="module" src="{s.strip()}"></script>\n' for s in meta.get("modules", "").split(",") if s.strip())
    loader = meta.get("loader") == "1"
    # Keep time-limited announcements out of the active UI after their expiry.
    # Update these values for future notices; never present expired instructions as urgent.
    notice_expiry = "2026-12-02"
    notice_message = ("All PhD shortlisted candidates need to report to SJMSOM building on "
                      "2nd December 2026 at 8:30 AM. Candidates are required to bring their research proposal along.")
    announcement = (f'<aside class="site-announcement" data-expires="{notice_expiry}"><div class="wrap">'
                    f'<strong>Important notice:</strong> {html_lib.escape(notice_message)}</div></aside>') if date.today().isoformat() <= notice_expiry else ""
    html = HEAD.format(announcement=announcement, title=html_lib.escape(meta["title"]), description=html_lib.escape(meta["description"], quote=True), extra=extra, nav=active, navlinks=links,
                       loader_head=LOADER_HEAD if loader else "",
                       loader_body=LOADER_BODY.format(mark=loader_mark()) if loader else "") \
        + body.rstrip() + "\n" + FOOT.format(footlinks=foot, scripts=scripts)
    html = re.sub(r'"(assets/[\w./-]+\.(?:css|js))"', lambda m: f'"{m.group(1)}?v={stamp(m.group(1))}"' if (OUT / m.group(1)).is_file() else m.group(0), html)
    (OUT / f"{name}.html").write_text(html)
    print("built", name)


if __name__ == "__main__":
    names = sys.argv[1:] or [p.stem for p in (HERE / "pages").glob("*.html")]
    for n in names:
        build(n)
