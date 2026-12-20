"""Wrap page bodies (pages/<name>.html) in the shared header/footer and write to /srv/www/motilal.

Each body file starts with three comment lines:
<!-- title: ... -->
<!-- description: ... -->
<!-- nav: index|about|people|research|news-events|programs|careers|contact -->
The token {{GRAPH}} is replaced with the network-graph SVG.
"""
import hashlib, pathlib, re, sys
from pathlib import Path

HERE = pathlib.Path(__file__).parent
OUT = Path(__file__).resolve().parent.parent
GRAPH_PATH = HERE / "graph.svg.txt"
GRAPH = GRAPH_PATH.read_text().strip() if GRAPH_PATH.exists() else ""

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
<html lang="en">
<head>
  <meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="author" content="Motilal Oswal Centre for Capital Markets, IIT Bombay">
<meta name="theme-color" content="#0a1e37">

{extra}

<link rel="icon" type="image/png" href="motilal_images/web/favicon.png">
<link rel="apple-touch-icon" href="motilal_images/web/favicon.png">

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">

<link rel="stylesheet" href="assets/site.css">
<link rel="stylesheet" href="assets/motion.css">
  <style>
    /* Shared navigation dropdowns */
    .site-header .nav .has-dropdown {{
      position: relative;
      display: inline-flex;
      align-items: center;
      border-radius: 6px;
      transition: background-color .2s ease, box-shadow .2s ease;
    }}
    .site-header .nav .dropdown-trigger {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 20px;
      min-width: 20px;
      margin-left: 0;
      height: 40px;
      padding: 0;
      border: 0;
      background: transparent;
      color: inherit;
      cursor: pointer;
      vertical-align: middle;
      border-radius: 0 6px 6px 0;
      transition: color .2s ease;
    }}
    /* The heading and arrow share one full-width hover/focus highlight. */
    .site-header .nav .has-dropdown:hover,
    .site-header .nav .has-dropdown:focus-within {{
      background: rgba(255,255,255,.12);
      box-shadow: 0 0 0 1px rgba(242,198,109,.28);
    }}
    .site-header .nav .has-dropdown:hover > .dropdown-trigger,
    .site-header .nav .has-dropdown:focus-within > .dropdown-trigger,
    .site-header .nav .dropdown-trigger:hover,
    .site-header .nav .dropdown-trigger:focus-visible {{
      color: #f2c66d;
      outline: none;
    }}
    .site-header .nav .dropdown-trigger::after {{
      content: "";
      width: 7px;
      height: 7px;
      border-right: 1.5px solid currentColor;
      border-bottom: 1.5px solid currentColor;
      transform: rotate(45deg) translateY(-2px);
      transition: transform .2s ease, border-color .2s ease;
    }}
    .site-header .nav .has-dropdown:hover > .dropdown-trigger::after,
    .site-header .nav .has-dropdown:focus-within > .dropdown-trigger::after,
    .site-header .nav .dropdown-trigger:hover::after,
    .site-header .nav .dropdown-trigger:focus-visible::after {{
      border-color: #f2c66d;
    }}
    .site-header .nav .has-dropdown.dropdown-open > .dropdown-trigger::after {{
      transform: rotate(225deg) translate(-1px, -1px);
    }}
    .site-header .nav .dropdown-menu {{
      position: absolute;
      z-index: 1000;
      display: flex;
      flex-direction: column;
      align-items: stretch;
      top: 100%;
      left: 0;
      min-width: 220px;
      max-height: min(65vh, 420px);
      overflow-y: auto;
      overscroll-behavior: contain;
      margin: 0;
      padding: 6px 0;
      list-style: none;
      background: #0a1e37;
      color: #ffffff;
      border: 1px solid rgba(255,255,255,.22);
      border-radius: 6px;
      box-shadow: 0 12px 28px rgba(0,0,0,.3);
    }}
    .site-header .nav .dropdown-menu[hidden] {{ display: none !important; }}
    .site-header .nav .dropdown-menu > li {{ position: relative; display: block; width: 100%; }}
    .site-header .nav .dropdown-menu a {{
      display: block;
      width: 100%;
      padding: 11px 42px 11px 16px;
      color: #ffffff !important;
      background: transparent;
      text-align: left;
      line-height: 1.45;
      white-space: normal;
    }}
    .site-header .nav .dropdown-menu a:hover,
    .site-header .nav .dropdown-menu a:focus-visible {{
      background: #173b63;
      color: #ffffff !important;
    }}
    .site-header .nav .dropdown-menu .dropdown-trigger {{
      position: absolute;
      top: 2px;
      right: 5px;
      color: #ffffff !important;
      background: transparent;
    }}
    /* Nested menus expand vertically below their parent item. */
    .site-header .nav .dropdown-menu .dropdown-menu {{
      position: static;
      display: flex;
      flex-direction: column;
      align-items: stretch;
      top: auto;
      left: auto;
      width: 100%;
      min-width: 0;
      max-height: none;
      overflow: visible;
      margin: 0;
      padding: 2px 0 4px 12px;
      border: 0;
      border-top: 1px solid rgba(255,255,255,.14);
      border-radius: 0;
      box-shadow: none;
      background: #102b50;
    }}
    @media (max-width: 900px) {{
      .site-header .nav .dropdown-menu,
      .site-header .nav .dropdown-menu .dropdown-menu {{
        position: static;
        min-width: 0;
        margin: 4px 0 6px 14px;
        padding: 3px 0;
        border: 0;
        border-left: 1px solid rgba(255,255,255,.25);
        border-radius: 0;
        box-shadow: none;
        background: #0a1e37;
      }}
      .site-header .nav .dropdown-menu .dropdown-menu {{
        background: #102b50;
      }}
      .site-header .nav .dropdown-menu a {{ white-space: normal; }}
      .site-header .nav > ul > .has-dropdown {{ width: fit-content; max-width: 100%; }}
      .site-header .nav > ul > .has-dropdown > .dropdown-trigger {{ min-width: 44px; width: 44px; height: 44px; }}
      .site-header .nav .dropdown-menu .dropdown-trigger {{ right: 8px; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .site-header .nav .dropdown-trigger::after {{ transition: none; }}
    }}
  </style>
{loader_head}</head>
<body class="page-{nav}">
{loader_body}<a class="skip" href="#main">Skip to content</a>
<header class="site-header is-dark">
  <div class="wrap">
    <a class="brand" href="index.html" aria-label="Motilal Oswal Centre for Capital Markets, IIT Bombay — home">
      <img class="iitb on-light" src="motilal_images/web/iitblogodark.png" alt="IIT Bombay" width="240" height="234">
      <img class="iitb on-dark" src="motilal_images/web/iitblogo.png" alt="" width="240" height="234">
      <span class="bar" aria-hidden="true"></span>
      <img class="moccm on-light" src="motilal_images/web/moccm-logo.png" alt="Motilal Oswal Centre for Capital Markets" width="640" height="247">
      <img class="moccm on-dark" src="motilal_images/web/moccm-logo-light.png" alt="" width="640" height="247">
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav"><span class="bars" aria-hidden="true"></span>Menu</button>
    <nav class="nav" id="site-nav" aria-label="Main">
      <ul>
{navlinks}
      </ul>
    </nav>
  </div>
</header>

<!-- Shared announcement ticker: appears on every page built by build.py -->
<section class="site-ticker" aria-label="Important announcement">
  <div class="site-ticker-inner">
    <span class="site-ticker-label">
      <span aria-hidden="true">🔔</span> Urgent Update
    </span>

    <div class="site-ticker-window">
      <div class="site-ticker-track">
        <span class="site-ticker-message">
          <strong>⚠️ IMPORTANT NOTICE:</strong>
          All PhD shortlisted candidates need to report to SJMSOM building on
          2nd December 2026 at 8:30 AM. Candidates are required to bring their
          research proposal along.
        </span>
        <span class="site-ticker-message" aria-hidden="true">
          <strong>⚠️ IMPORTANT NOTICE:</strong>
          All PhD shortlisted candidates need to report to SJMSOM building on
          2nd December 2026 at 8:30 AM. Candidates are required to bring their
          research proposal along.
        </span>
      </div>
    </div>
  </div>
</section>

<main id="main">
"""

FOOT = """</main>
<footer class="site-footer">
  <div class="wrap">
    <div>
      <h2>Motilal Oswal Centre for Capital Markets</h2>
      <p>Indian Institute of Technology Bombay<br>Academia-led. Research-driven. Industry-focused.</p>
    </div>
    <div>
      <h3>Contact</h3>
      <address>
        IIT Bombay, Powai, Mumbai – 400076<br>
        <a href="mailto:office.ccm@iitb.ac.in">office.ccm[at]iitb.ac.in</a><br>
        </address>
    </div>
    <nav aria-label="Footer">
      <h3>Explore</h3>
      <ul>
{footlinks}
      </ul>
    </nav>
    <p class="legal">© 2026 Motilal Oswal Centre for Capital Markets, IIT Bombay. All rights reserved.</p>
  </div>
</footer>
<script src="assets/vendor/gsap.min.js" defer></script>
<script src="assets/vendor/ScrollTrigger.min.js" defer></script>
<script src="assets/vendor/SplitText.min.js" defer></script>
<script src="assets/vendor/lenis.min.js" defer></script>
<script src="assets/site.js" defer></script>
<script src="assets/motion.js" defer></script>
<script>
  (function () {{
    var nav = document.getElementById('site-nav');
    if (!nav) return;
    var items = Array.prototype.slice.call(nav.querySelectorAll('.has-dropdown'));

    function closeItem(item) {{
      item.classList.remove('dropdown-open');
      var button = item.querySelector(':scope > .dropdown-trigger');
      var menu = item.querySelector(':scope > .dropdown-menu');
      if (button) button.setAttribute('aria-expanded', 'false');
      if (menu) menu.hidden = true;
      item.querySelectorAll('.has-dropdown').forEach(function (child) {{
        closeItem(child);
      }});
    }}

    function closeSiblings(item) {{
      var parent = item.parentElement;
      Array.prototype.forEach.call(parent.children, function (sibling) {{
        if (sibling !== item && sibling.classList.contains('has-dropdown')) closeItem(sibling);
      }});
    }}

    var desktopHover = window.matchMedia('(hover: hover) and (pointer: fine)');

function openItem(item) {{
  var button = item.querySelector(':scope > .dropdown-trigger');
  var menu = item.querySelector(':scope > .dropdown-menu');

  if (!button || !menu) return;

  closeSiblings(item);

  item.classList.add('dropdown-open');
  menu.hidden = false;
  button.setAttribute('aria-expanded', 'true');
}}

items.forEach(function (item) {{
  var button = item.querySelector(':scope > .dropdown-trigger');
  var menu = item.querySelector(':scope > .dropdown-menu');

  if (!button || !menu) return;

  button.addEventListener('click', function (event) {{
    event.preventDefault();
    event.stopPropagation();

    var opening = menu.hidden;

    if (opening) {{
      openItem(item);
    }} else {{
      closeItem(item);
    }}
  }});

  item.addEventListener('mouseenter', function () {{
    if (desktopHover.matches) {{
      openItem(item);
    }}
  }});

  item.addEventListener('mouseleave', function () {{
    if (desktopHover.matches) {{
      closeItem(item);
    }}
  }});
}});

    document.addEventListener('click', function (event) {{
      if (!nav.contains(event.target)) items.forEach(closeItem);
    }});
    nav.addEventListener('keydown', function (event) {{
      if (event.key === 'Escape') {{
        items.forEach(closeItem);
        var lastButton = event.target.closest('.dropdown-trigger');
        if (lastButton) lastButton.focus();
      }}
    }});
  }})();
</script>
{scripts}</body>
</html>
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
    meta = dict(re.findall(r"<!-- (\w+): (.*?) -->", src.split("\n\n", 1)[0]))
    body = re.sub(r"\A(?:<!-- \w+: .*? -->\n)+", "", src).replace("{{GRAPH}}", GRAPH)
    active = meta.get("nav", name)
    dropdowns = {
        "people": [
            ("Faculty", "people.html#faculty"),
            ("Staff", "people.html#team", [
                ("Postdoctoral Researcher", "people.html#postdoctoral"),
            ]),
            ("Students", "people.html#students", [
                ("PhD Students", "people.html#phd-students"),
            ]),
        ],
        "research": [
            ("Publications", "research.html#publications"),
            ("Projects", "research.html#projects"),
            ("Schedule an appointment to discuss", "student-proposals.html"),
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
    html = HEAD.format(title=meta["title"], description=meta["description"], extra=extra, nav=active, navlinks=links,
                       loader_head=LOADER_HEAD if loader else "",
                       loader_body=LOADER_BODY.format(mark=loader_mark()) if loader else "") \
        + body.rstrip() + "\n" + FOOT.format(footlinks=foot, scripts=scripts)
    html = re.sub(r'"(assets/[\w./-]+\.(?:css|js))"', lambda m: f'"{m.group(1)}?v={stamp(m.group(1))}"', html)
    (OUT / f"{name}.html").write_text(html)
    print("built", name)


if __name__ == "__main__":
    names = sys.argv[1:] or [p.stem for p in (HERE / "pages").glob("*.html")]
    for n in names:
        build(n)
