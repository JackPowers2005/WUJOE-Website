#!/usr/bin/env python3
"""Bundle the multi-page WUJOE site into one self-contained HTML file.

An Artifact is a single file at a single URL, so every page becomes a hash
route behind one shared nav and footer. Everything is inlined: the stylesheet,
the scripts, the fonts (see fetch_fonts.py) and every image as a data URI.

    python3 fetch_fonts.py    # once, writes fonts.css
    python3 bundle.py         # writes wujoe-share.html

Then publish wujoe-share.html as an Artifact, passing the existing URL so the
link stays the same. Publishing adds the doctype and <head>, so the file itself
has none.
"""
import base64, io, os, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_site(start):
    """Locate the site root (the folder holding index.html).

    Works both from wujoe-build/ next to wujoe-website/, and from a checkout
    where this script lives in tools/ and the site sits at the repo root.
    """
    d = start
    for _ in range(3):
        if os.path.isfile(os.path.join(d, "index.html")):
            return d
        sib = os.path.join(d, "wujoe-website")
        if os.path.isfile(os.path.join(sib, "index.html")):
            return sib
        d = os.path.dirname(d)
    raise SystemExit("bundle.py: could not find the site (no index.html found)")


SITE = _find_site(os.path.dirname(HERE))
OUT = os.path.join(HERE, "wujoe-share.html")

ROUTES = [                       # slug, source file, nav label it activates
    ("home",       "index.html",                                     "Home"),
    ("articles",   "articles.html",                                  "Articles"),
    ("leadership", "leadership.html",                                "Leadership"),
    ("betting",    "articles/missouri-sports-betting.html",          "Articles"),
    ("zoning",     "articles/stl-zoning-reform.html",                "Articles"),
    ("ai-jobs",    "articles/ai-knowledge-workers.html",             "Articles"),
    ("stablecoin", "articles/stablecoin-digital-dollarization.html", "Articles"),
    ("ai",         "articles/ai-midwestern-markets.html",            "Articles"),
    # TEMPORARILY WITHDRAWN -- the school-funding review is not published on the
    # site right now; re-enable this route when the authors finish their
    # revision.
    # ("schools",    "articles/stl-school-funding.html",               "Articles"),
    ("hb3231",     "articles/hb3231-st-louis.html",                  "Articles"),
]
SLUGS = {os.path.basename(path): slug for slug, path, _ in ROUTES}

MAXW = {"team": 620, "figs": 1000, "photo": 2100}
_cache = {}


def data_uri(rel):
    if rel in _cache:
        return _cache[rel]
    path = os.path.join(SITE, rel)
    ext = os.path.splitext(rel)[1].lower()
    if ext == ".svg":
        uri = "data:image/svg+xml;base64," + base64.b64encode(open(path, "rb").read()).decode()
    else:
        im = Image.open(path)
        cap = (MAXW["team"] if "/team/" in rel
               else MAXW["figs"] if re.search(r"fig\d", rel)
               else MAXW["photo"])
        if im.width > cap:
            im = im.resize((cap, round(im.height * cap / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True, progressive=True)
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    _cache[rel] = uri
    print(f"    inlined {rel:44} {len(uri)/1024:7.0f} KB")
    return uri


def drop_withdrawn(html):
    """Remove blocks the site has commented out as TEMPORARILY WITHDRAWN.

    They stay in the page source so they are trivial to restore, but the
    published bundle should not carry an unpublished article's copy -- or pay
    to inline its thumbnail.
    """
    return re.sub(r"[ \t]*<!--\s*TEMPORARILY WITHDRAWN.*?-->\s*", "\n", html, flags=re.S)


def inline_images(html):
    def rep(m):
        rel = re.sub(r"^\.\./", "", m.group(2))
        rel = rel.split("?", 1)[0]        # drop the cache-busting ?v= before resolving
        if not os.path.exists(os.path.join(SITE, rel)):
            return m.group(0)
        return m.group(1) + data_uri(rel) + m.group(3)
    return re.sub(r'(src=")((?:\.\./)?assets/[^"]+)(")', rep, html)


def route_links(html, slug):
    """Send every link to one of our own pages through the router.

    "#about" on the home page becomes "#/home|about", and
    "articles.html?topic=fiscal#results" becomes "#/articles?topic=fiscal|results".
    """
    def rep(m):
        page, query, section = m.group(1), m.group(2) or "", m.group(3)
        to = SLUGS.get(os.path.basename(page)) if page else slug
        if to is None:
            return m.group(0)
        return f'href="#/{to}{query}{"|" + section if section else ""}"'
    return re.sub(r'href="([\w./-]*)(\?[^"#]*)?(?:#([^"]*))?"', rep, html)


def route_ids(html, slug):
    """Pages share ids (every one has #main, both papers #introduction), so put
    the route in front of each, in the form route_links writes. An anchor then
    still names its target exactly."""
    html = re.sub(r'(\sid=")', rf"\1/{slug}|", html)
    return html.replace("url(#", f"url(#/{slug}|")    # the hero drawing's mask and gradients


ROUTER = r"""// Hash routing for the single-file copy. The site's own scripts run unchanged;
// this only decides which page shows and where on it to land.
(function () {
  var routes = [].slice.call(document.querySelectorAll(".route"));
  var archive = document.querySelector('.route[data-route="articles"]');
  var lightbox = document.getElementById("lightbox");
  var current = null;

  // script.js reads the archive's search from the address only once, as it starts
  var search = function (query) {
    var params = new URLSearchParams(query);
    var pills = [].slice.call(archive.querySelectorAll(".filter-pill"));
    var pill = pills.filter(function (p) { return p.dataset.filter === params.get("topic"); })[0];
    archive.querySelector(".search input").value = params.get("q") || "";
    (pill || pills[0]).click();
  };

  // Images decode after a page is shown, which changes its height and drops an
  // early scroll. Keep re-anchoring until the target holds still, or we run out
  // of patience. setTimeout, not rAF: rAF is paused in a background tab, so a
  // link opened in one would never reach its section.
  var settle = function (target) {
    var last = null, tries = 0;
    target.classList.remove("reveal");   // its entrance would shift where it measures
    (function again() {
      target.scrollIntoView({ behavior: "instant" });
      if (window.scrollY === last && tries > 1) return;
      last = window.scrollY;
      if (++tries < 14) setTimeout(again, 120);
    })();
  };

  var show = function () {
    // "#/articles?topic=fiscal|results": a page, then maybe a search and a section
    var at = location.hash.match(/^#\/([^?|]+)(\?[^|]*)?(\|.+)?$/) || [];
    var route = routes.filter(function (r) { return r.dataset.route === at[1]; })[0] || routes[0];
    var arriving = route !== current;

    if (arriving) {
      if (lightbox.classList.contains("open")) lightbox.click();
      routes.forEach(function (r) { r.hidden = r !== route; });
      document.querySelectorAll(".nav-links a").forEach(function (a) {
        a.classList.toggle("active", a.textContent === route.dataset.nav);
        if (a.hash === "#/" + route.dataset.route) a.setAttribute("aria-current", "page");
        else a.removeAttribute("aria-current");
      });
      document.querySelector(".skip-link").href = "#/" + route.dataset.route + "|main";
      current = route;
    }

    if (at[2] && route === archive) {
      search(at[2]);
      // script.js keeps the search after the "?". Left here as well, this copy of
      // it would undo a later choice on reload.
      try {
        history.replaceState(null, "", location.pathname + location.search + "#/articles" + (at[3] || ""));
      } catch (e) { /* a sandboxed frame has no address to change */ }
    }

    var target = at[3] && document.getElementById("/" + at[1] + at[3]);
    if (target && arriving) settle(target);
    else if (target) target.scrollIntoView();
    else window.scrollTo({ top: 0, behavior: arriving ? "instant" : "auto" });

    // The contents list follows scrolling, and arriving at the top may not scroll
    if (arriving) window.dispatchEvent(new Event("scroll"));
  };

  document.addEventListener("click", function (e) {
    var link = e.target.closest('a[href^="#/"]');
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey) return;   // it opens in a new tab or window
    // A plain link to the archive opens it afresh, as loading its page would
    if (link.hash === "#/articles") search("");
    // A link to where the reader already is changes no hash, so no event follows
    if (link.hash === location.hash) show();
  });

  // The home page search. Listening for the button's click covers the Enter key
  // too, and still works in a frame that is not allowed to submit forms.
  var form = document.querySelector(".hero .search");
  form.querySelector("button").addEventListener("click", function (e) {
    e.preventDefault();
    location.hash = "/articles?" + new URLSearchParams(new FormData(form)) + "|results";
  });

  window.addEventListener("hashchange", show);
  show();
})();
"""


def read(rel):
    with open(os.path.join(SITE, rel), encoding="utf-8") as f:
        return f.read()


def build():
    with open(os.path.join(HERE, "fonts.css"), encoding="utf-8") as f:
        fonts = f.read()

    # The nav and footer are the home page's, shared by every route
    home = drop_withdrawn(read("index.html"))
    top = home[home.index("<body>") + len("<body>"):home.index("<main ")]
    top = top.replace(' class="active" aria-current="page"', "")    # the router marks the current page
    footer = home[home.index("<!-- Footer -->"):home.index("</body>")]

    routes = []
    for slug, path, label in ROUTES:
        print(f"  route /{slug}")
        page = drop_withdrawn(read(path))
        main = page[page.index("<main "):page.index("</main>") + len("</main>")]
        main = main.replace("<main ", f'<main class="route" data-route="{slug}" data-nav="{label}" hidden ', 1)
        main = main.replace(' loading="lazy"', "")    # data URIs; lazy only hides layout height
        routes.append(inline_images(route_links(route_ids(main, slug), slug)))

    scripts = (read("script.js"), read("articles/paper.js"), ROUTER)
    doc = "\n".join([
        f"<style>\n{fonts}\n\n{read('styles.css')}</style>",
        '<noscript><style>.route[data-route="home"] { display: block !important; }</style></noscript>',
        route_links(top, "home"),
        *routes,
        route_links(footer, "home"),
        *(f"<script>\n{js}</script>" for js in scripts),
    ]) + "\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"\nbundle: {OUT}  {os.path.getsize(OUT)/1024/1024:.2f} MB")


if __name__ == "__main__":
    print("bundling WUJOE site:")
    build()
