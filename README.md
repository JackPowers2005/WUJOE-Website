# WUJOE — Washington University Journal of Economics

The Journal's website. A static site: plain HTML, one stylesheet, two small
scripts, no build step and no dependencies. Articles are published on a rolling
basis rather than in numbered issues.

## Running it locally

```bash
python3 serve.py
```

Then open http://localhost:8765/. **Do not open the `.html` files directly**
(`file://`) — Safari sandboxes a `file://` page to its own folder, so an article
inside `articles/` cannot reach `../styles.css` and every link back to the site
root fails with "Ignoring request to load this main resource because it is
outside the sandbox."

`serve.py` is not just a file server. It sends `Cache-Control: no-store` and
rewrites internal links to `page.html?b=<hash-of-that-file>` as it serves them.
Both exist because a plain `python3 -m http.server` sends only `Last-Modified`,
which lets Safari apply "heuristic freshness" and reuse a stored page without
asking the server whether it changed. That produced two genuinely confusing
bugs during development — a replaced headshot that kept rendering the previous
photo, and a withdrawn article that kept appearing on the homepage — because the
browser was showing HTML that no longer existed on disk. The link stamping is
what actually fixes it: no-store stops new stale copies being stored, but
nothing sent from a server can invalidate a response the browser has already
decided not to re-request, whereas a URL that changes with the file's contents
can never match a stale entry. Stamping happens in-flight only; the files on
disk keep clean `href`s.

## Layout

```
index.html          home
articles.html       article index, with keyword search and topic filters
leadership.html     executive board and former members
articles/           one file per published review
  paper.js          shared article behaviour (contents list, figure lightbox)
styles.css          all styling, design tokens at the top
script.js           navigation, scroll reveals, homepage entrance, archive search
assets/
  team/             portraits, 3:4, up to 840x1120
  topics/           article cover images
  *fig*.png         figures extracted from the authors' original PDFs
tools/              see below — not needed to run or edit the site
```

### Asset URLs carry a content hash

Image `src`s look like `assets/team/jack-powers.jpg?v=92bb2d66`, and
`styles.css`, `script.js` and `paper.js` are versioned the same way. The hash is
the first 8 characters of the file's MD5. **When you replace an image or edit the
CSS or a script, update the hash** (or drop the query entirely) — otherwise
browsers that already hold the old file will keep serving it. This is the same
staleness problem described above, and the reason the site is explicit about it.

## Editing

Design tokens — colours, fonts, spacing scale, easing curves — are CSS custom
properties at the top of `styles.css`. The navy is `--navy`, the gold accent is
`--gold`.

The homepage hero animation deserves a warning, because it broke twice in Safari
in ways that were hard to diagnose:

- **Every element's base style must be its finished, visible state.** The hidden
  state belongs only inside `@keyframes`, reached with
  `animation-fill-mode: backwards`. If an animation never runs, the element is
  simply already correct.
- **Never gate visibility on JavaScript**, and never animate `visibility` —
  Safari does not reliably run a zero-second `visibility` animation, so using one
  as a failsafe leaves text permanently invisible.
- The Gateway Arch is an SVG `stroke-dasharray` / `stroke-dashoffset` draw. Do
  not add `vector-effect="non-scaling-stroke"` to it: that makes the dash
  lengths screen-relative rather than path-relative, so the dash no longer
  covers the stretched path and the last stretch of the Arch never draws.
- The skyline is generated, not hand-drawn. Change it in
  `tools/gen_hero_scene.py` and run that script, which rewrites the drawing in
  `index.html` between the two `hero-scene` comments. If the Arch itself
  changes, copy the dash length the script prints into `arch-draw` in
  `styles.css`.

### Adding a review

Copy an existing file in `articles/` and replace its contents, then copy its
card into `articles.html`, `index.html` and the "Related reviews" of the other
articles. The home page and the archive list cards newest first. Four things are
easy to miss:

- On `articles.html`, `data-categories` lists the topic filters the review
  belongs to, and `data-keywords` holds extra words the search should find it
  by. The title, summary, authors and topics are searched already.
- `--zoom` and `--focus` in a card's `style` crop its cover to the subject. Most
  covers need neither.
- Give each figure's `<img>` its `width` and `height` in pixels. The browser
  then keeps room for it, and the contents links land in the right place even
  before the figure has loaded. Leave out `loading="lazy"` there: a figure that
  has not loaded yet prints as an empty box.
- For the single-file copy, add the review to `ROUTES` in `tools/bundle.py`.

## Temporarily withdrawn content

Search the project for `TEMPORARILY WITHDRAWN`. Blocks marked that way are
commented out rather than deleted — currently the school-funding review, which
is unlinked from the site while its authors revise it. The article itself is
intact at `articles/stl-school-funding.html` and still loads at its own URL; only
the links to it are commented out. To restore it, delete the comment wrappers
and re-enable the matching route in `tools/bundle.py`.

## tools/

Not required to run or edit the site.

- `bundle.py` — collapses the whole site into one self-contained HTML file, with
  every page as a hash route (`#/home`, `#/articles`, …) and the stylesheet,
  fonts and images inlined. Used to publish a single-file shareable copy. It
  strips `TEMPORARILY WITHDRAWN` blocks, so unpublished drafts do not travel
  inside the shared file. Needs Pillow (`pip install pillow`). Run
  `fetch_fonts.py` first — it needs `fonts.css`.
- `fetch_fonts.py` — downloads the web fonts and writes `tools/fonts.css`
  (latin + greek subsets only). Needs `curl` and network access. Not committed,
  since it is generated.
- `gen_hero_scene.py` — draws the homepage skyline and writes it into
  `index.html`.

## Deploying to GitHub Pages

The site lives at the repository root, so Pages can serve it as-is: repository
Settings → Pages → Source "Deploy from a branch", branch `main`, folder `/`.

The link-preview tags in each page's `<head>` (`og:image` and `twitter:image`)
carry the full address, `https://www.wujoe.org/assets/og-cover.png`, because
LinkedIn, Slack and iMessage ignore a relative path. If the domain changes,
change it there too.

## Note on images

`assets/topics/hb3231.jpg` is a photograph of the St. Louis skyline. Confirm the
Journal has permission to publish it if it is not the Journal's own.

Three covers come from Wikimedia Commons and are free to use without credit:

- `assets/topics/sports-betting.jpg` — "Stadium Seating", Velo City STL, 2012,
  CC0. https://commons.wikimedia.org/wiki/File:Stadium_Seating.jpg
- `assets/topics/stl-zoning-reform.jpg` — "Row of houses on an unidentified
  street", Missouri History Museum, taken 1900–1920, public domain. The museum
  names neither the street nor the city, so do not caption it as a real place.
  https://commons.wikimedia.org/wiki/File:Row_of_houses_on_an_unidentified_street.jpg
- `assets/topics/ai-knowledge-workers.jpg` — "Lone office worker", Jadon Barnes,
  CC0. https://commons.wikimedia.org/wiki/File:Lone_office_worker_(Unsplash).jpg

Four figures are FRED graphs: `assets/ai-employment-fig1.png` and `fig2.png`, and
`assets/hb3231-fig1.png` and `fig2.png`. FRED lets a website show its graphs if
they keep the FRED logo and the page carries its credit line, which is the
`.paper-credit` paragraph on both articles' pages.
Terms: https://fred.stlouisfed.org/legal/

`assets/og-cover-square.png` is currently unreferenced. It is kept here rather
than deleted; remove it if you do not want it.
