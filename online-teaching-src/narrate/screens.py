"""Turn each script line's [screen cues] into a 1280x720 screenshot of the real portfolio page.

    python screens.py            # pictures for every line of every script, plus cue-map.md
    python screens.py 3 5        # only scripts 3 and 5 (cue-map.md still covers all ten)
    python screens.py --map      # only rewrite cue-map.md, no pictures

Pictures land in shots/N-LL.png. The pages are read from PORTFOLIO_URL (default http://localhost:8080), so
that server must be running (python -m http.server 8080 from the repo root). The pages' password gate is
skipped by setting the same localStorage value the gate checks.

How a line's picture is chosen: the cues before the line (and any cue written inside it) are replayed in
order, starting from the top of the first page, and whatever page and scroll position they leave is the
picture. A cue that cannot be matched leaves the picture where it was and is flagged in cue-map.md.
To correct one, add it to screens.json (see the _help entry there); an override replaces the guess.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from urllib.parse import urljoin, urlparse

import scripts as sc

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SHOTS = os.path.join(HERE, "shots")
OVERRIDES = os.path.join(HERE, "screens.json")
CUEMAP = os.path.join(HERE, "cue-map.md")
SITE = (os.environ.get("PORTFOLIO_URL") or "http://localhost:8080").rstrip("/")
BASE = SITE + "/online-teaching/"
GATE_HASH = "152a8baa4d14950f3dbd8c9fe3046988a5f63e1e66cc72aa42f1f1adc91fdb58"
W, H = 1280, 720
OFFSET = 80          # space left above a heading or element that a cue scrolls to

_STOP = {"the", "a", "an", "card", "page", "through", "to", "link", "of"}

JS_HELPERS = r"""
() => {
  const norm = s => (s || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim();
  const top = el => el.getBoundingClientRect().top + window.scrollY;
  const heads = () => [...document.querySelectorAll('h1,h2,h3,h4')].filter(h => !h.closest('header,nav,footer') && norm(h.textContent));
  window.__ns = {
    norm, top,
    heading(q) {
      const n = norm(q), hs = heads();
      const hit = hs.find(h => norm(h.textContent) === n) || hs.find(h => norm(h.textContent).startsWith(n))
        || hs.find(h => norm(h.textContent).includes(n));
      return hit ? top(hit) : null;
    },
    lastH2() { const h = heads().filter(h => h.tagName === 'H2'); return h.length ? top(h[h.length - 1]) : null; },
    sel(css, nth) { const els = document.querySelectorAll(css); return els[nth || 0] ? top(els[nth || 0]) : null; },
    cards() { return [...document.querySelectorAll('a.link-card')].map(a => ({
      title: (a.querySelector('strong') || a).textContent.trim(), text: a.textContent.trim(), href: a.href})); },
    gate() { return !!document.getElementById('gate-form'); },
  };
}
"""


def _words(s: str) -> list:
    return [w for w in re.sub(r"[^a-z0-9]+", " ", s.lower().replace("&", " and ")).split() if w not in _STOP]


def load_overrides() -> dict:
    try:
        with open(OVERRIDES, encoding="utf-8") as f:
            return {k: v for k, v in json.load(f).items() if re.match(r"^\d+-\d+$", k)}
    except FileNotFoundError:
        return {}


# ---------------------------------------------------------------- cue words -> where on the page
# Phrases after "Scroll to ..." that are not a heading's own text. First match wins.
TARGETS = [   # (pattern, target, is_a_guess)
    (r"three course cards|course cards", ("heading", "Three courses"), False),
    (r"first table|^table|two tables|^tables", ("selector", "table", 0), False),
    (r"embedded pdf", ("selector", "iframe", 0), False),
    (r"publications", ("selector", "iframe", 0), True),
    (r"second and third videos", ("selector", "video", 1), True),
    (r"first video", ("selector", "video", 0), False),
    (r"video", ("selector", "video", 0), True),
    (r"quotes", ("heading", "In their words"), False),
    (r"note at the bottom", ("heading", "Next"), True),
    (r"last section", ("last_h2",), True),
    (r"rubric", ("heading", "Rubric"), False),
    (r"sample comment", ("heading", "A sample comment"), False),
    (r"summary", ("heading", "Summary"), False),
    (r"wwu", ("heading", "Teaching at Western Washington"), False),
    (r"program work", ("heading", "Program work"), False),
    (r"awards and grants|awards", ("heading", "Awards"), False),
    (r"zine archive", ("heading", "The Zine Archive"), False),
    (r"student comments", ("heading", "What students have said"), True),
]


class Resolver:
    """Replays cues against the live pages (it needs them to find the cards a cue clicks on)."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.pg = ctx.new_page()
        self._cards, self._seen = {}, {}

    def open(self, rel: str):
        url = urljoin(BASE, rel)
        if self.pg.url != url:
            self.pg.goto(url, wait_until="networkidle")
        self.pg.evaluate(JS_HELPERS)
        if self.pg.evaluate("__ns.gate()"):
            raise RuntimeError(f"The password gate is showing on {url}")

    def cards(self, rel: str) -> list:
        if rel not in self._cards:
            self.open(rel)
            self._cards[rel] = self.pg.evaluate("__ns.cards()")
        return self._cards[rel]

    def exists(self, spec: dict) -> bool:
        self.open(spec["page"])
        k = spec["kind"]
        if k == "top":
            return True
        if k == "heading":
            return self.pg.evaluate("q => __ns.heading(q)", spec["query"]) is not None
        if k == "last_h2":
            return self.pg.evaluate("__ns.lastH2()") is not None
        if k == "selector":
            return self.pg.evaluate("([c, n]) => __ns.sel(c, n)", [spec["query"], spec.get("nth", 0)]) is not None
        return True

    # -- one cue
    def apply(self, st: dict, cue: str) -> None:
        quotes = []
        text = re.sub(r'"([^"]+)"', lambda m: quotes.append(m.group(1)) or f"Q{len(quotes) - 1}", cue)
        for sent in re.split(r"(?<=\.)\s+|(?<=\bQ\d)\s+", text):
            low = sent.lower()
            m = re.search(r"\bopen ([\w/-]+\.html)", sent, re.I)
            if m:
                st.update(page=m.group(1), home=m.group(1), kind="top", query="", nth=0, pdf="", click="")
                st["notes"] = []
            elif low.startswith("open one rubric exhibit"):
                m2 = re.search(r"such as the ([^,.]+)", sent)
                self._click(st, m2.group(1) if m2 else "rubric")
                st.update(kind="heading", query="Rubric", nth=0)
                st["ret"] = True
                st["notes"].append("'Open one rubric exhibit': shows the first one (the consent plan), at its rubric, "
                                   "and stays there for the whole paragraph; override to show the five cards instead")
                continue
            elif low.startswith("open one of the two tables"):
                st.update(kind="selector", query="details", nth=0, click="details >> nth=0 >> summary")
                st["notes"].append("'Open one of the two tables': opens the first drop-down table (the online/hybrid comparison)")
                continue
            elif re.search(r"\breturn\b", low):
                st.update(page=st["home"], kind="top", query="", nth=0, pdf="", click="")
            m = re.search(r"\bclick (?:through to )?(.+?)(?:\.|$)", sent, re.I)
            if m and "open one" not in low and not m.group(1).lower().startswith(("the exhibit", "exhibit")):
                phrase = re.split(r"\s+and\s+scroll|,|\s+then\b", m.group(1))[0]
                qm = re.search(r"Q(\d+)", phrase)
                self._click(st, quotes[int(qm.group(1))] if qm else phrase)
            m = re.search(r"\bscroll to (.+?)\.?$", sent, re.I)
            if m:
                self._scroll_to(st, m.group(1), quotes)

    def _click(self, st: dict, phrase: str) -> None:
        phrase = re.sub(r"^the\s+", "", phrase.strip()).rstrip(".")
        cards = self.cards(st["home"])
        want = _words(phrase)
        hit = next((c for c in cards if _words(c["title"]) == want), None)
        if not hit and want:
            scored = [(sum(w in _words(c["text"]) for w in want) / len(want), c) for c in cards]
            best = max(scored, key=lambda t: t[0], default=(0, None))
            hit = best[1] if best[0] == 1 or (best[0] >= 0.5 and sum(t[0] == best[0] for t in scored) == 1) else None
        if not hit:
            st["notes"].append(f"nothing on {st['home']} matches the click \"{phrase}\"; picture left as it was")
            return
        rel = urlparse(hit["href"]).path
        rel = rel[len(urlparse(BASE).path):] if rel.startswith(urlparse(BASE).path) else rel.lstrip("/")
        st.update(page=rel, kind="top", query="", nth=0)
        if _words(phrase) != _words(hit["title"]):
            st["notes"].append(f"click \"{phrase}\" matched the card \"{hit['title']}\"")

    def _scroll_to(self, st: dict, phrase: str, quotes: list) -> None:
        qm = re.fullmatch(r"Q(\d+)", phrase.strip())
        if qm:
            st.update(kind="heading", query=quotes[int(qm.group(1))].strip(" ."), nth=0)
            return
        p = re.sub(r"^the\s+", "", phrase.strip().lower())
        guess = False
        for pat, tgt, guess in TARGETS:
            if re.search(pat, p):
                break
        else:
            tgt, guess = ("heading", re.sub(r"[.]", "", p)), True
        if tgt[0] == "heading":
            st.update(kind="heading", query=tgt[1], nth=0)
        elif tgt[0] == "last_h2":
            st.update(kind="last_h2", query="", nth=0)
        else:
            st.update(kind="selector", query=tgt[1], nth=tgt[2])
        st["pdf"] = "Publications" if "publications" in p else ""
        st["click"] = ""
        spec = {k: st[k] for k in ("page", "kind", "query", "nth")}
        if guess:
            st["notes"].append(f"\"{phrase}\" read as {describe(spec)}")


def describe(spec: dict) -> str:
    k = spec.get("kind", "top")
    if "y" in spec:
        return f"y={spec['y']}px"
    if k == "heading":
        return f"heading \"{spec['query']}\""
    if k == "selector":
        return f"{spec['query']}" + (f" #{spec.get('nth', 0) + 1}" if spec.get("nth") else "")
    if k == "last_h2":
        return "the last h2 section"
    return "top of page"


def resolve_all(res: Resolver, scripts: dict, only=None) -> dict:
    """{key: {"page", "kind", "query", "nth", "offset", "notes", "cues", "override"}} for every line."""
    over = load_overrides()
    out = {}
    for n, v in sorted(scripts.items()):
        st = {"page": "index.html", "home": "index.html", "kind": "top", "query": "", "nth": 0, "notes": []}
        for x in v["lines"]:
            k = f"{n}-{x['i']:02d}"
            cues = x["cues_before"] + x["cues_inline"]
            for cue in cues:
                res.apply(st, cue)
            spec = {a: st[a] for a in ("page", "kind", "query", "nth")}
            spec.update(pdf=st.get("pdf", ""), click=st.get("click", ""), offset=OFFSET, notes=list(st["notes"]), cues=cues, override=False)
            st["notes"] = []
            if st.pop("ret", None):          # "...then return": the next line starts back on the home page
                st.update(page=st["home"], kind="top", query="", nth=0)
                carry = False
            else:
                carry = True
            if k in over:
                o = over[k]
                spec = {"page": o.get("page", spec["page"]), "kind": "top", "query": "", "nth": o.get("nth", 0),
                        "offset": o.get("offset", OFFSET), "notes": ["override from screens.json"], "cues": cues,
                        "override": True}
                if "heading" in o:
                    spec.update(kind="heading", query=o["heading"])
                elif "selector" in o:
                    spec.update(kind="selector", query=o["selector"])
                elif "y" in o:
                    spec.update(kind="y", y=o["y"])
                if "click" in o:
                    spec["click"] = o["click"]
                if "pdf" in o:
                    spec["pdf"] = o["pdf"]
            else:
                if not res.exists(spec):
                    spec["notes"].append(f"{describe(spec)} not found on {spec['page']}; showing the top of the page")
                    spec.update(kind="top", query="")
                # a state that carried over from an earlier cue keeps its place for later lines
            out[k] = spec
            # carry state: if a target was missing, later lines still start from the (corrected) position
            if carry:
                st["click"] = spec.get("click", "")
                st.update(kind=spec["kind"], query=spec["query"], nth=spec["nth"], page=spec["page"])
    return out


# ---------------------------------------------------------------- taking the pictures
def _launch(p):
    return p.chromium.launch()


def _context(browser):
    ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, reduced_motion="reduce")
    ctx.add_init_script(f"try {{ localStorage.setItem('ot-gate', '{GATE_HASH}'); }} catch (e) {{}}")
    return ctx


def stand_in_pdf(pg, find: str) -> None:
    """Headless Chromium has no PDF viewer, so an embedded PDF would show blank. Swap the frame for a picture of
    the PDF's first page, or of the page and spot where `find` first appears (e.g. 'Publications')."""
    info = pg.evaluate("""() => { const f = document.querySelector('iframe[src$=".pdf"]'); if (!f) return null;
        const r = f.getBoundingClientRect(); return {src: new URL(f.getAttribute('src'), location.href).pathname, w: r.width, h: r.height}; }""")
    if not info:
        return
    import base64
    import pymupdf as fitz
    rel = info["src"][len(urlparse(BASE).path):]
    doc = fitz.open(os.path.join(REPO, "online-teaching", *rel.split("/")))
    page, y0 = doc[0], 0.0
    if find:
        for pg_ in doc:
            hits = pg_.search_for(find)
            if hits:
                page, y0 = pg_, max(0.0, hits[0].y0 - 70)
                break
    z = info["w"] / page.rect.width
    clip = fitz.Rect(0, y0, page.rect.width, min(page.rect.height, y0 + info["h"] / z))
    png = page.get_pixmap(matrix=fitz.Matrix(z, z), clip=clip).tobytes("png")
    url = "data:image/png;base64," + base64.b64encode(png).decode()
    pg.evaluate("""([u, w, h]) => { const f = document.querySelector('iframe[src$=".pdf"]'); const i = document.createElement('img');
        i.src = u; i.alt = ''; i.className = 'pdf-standin'; i.style.cssText = `display:block;width:${w}px;height:${h}px;object-fit:cover;object-position:top;background:#fff;border:1px solid #e2ded4;border-radius:12px`;
        f.replaceWith(i); return i.decode(); }""", [url, info["w"], info["h"]])


def shoot(pg, spec: dict, path: str) -> None:
    url = urljoin(BASE, spec["page"])
    pg.goto(url, wait_until="networkidle")
    pg.evaluate(JS_HELPERS)
    if pg.evaluate("__ns.gate()"):
        raise RuntimeError(f"The password gate is showing on {url}")
    pg.add_style_tag(content="html{scroll-behavior:auto !important} *{animation:none !important;transition:none !important}")
    pg.evaluate("document.fonts.ready")
    stand_in_pdf(pg, spec.get("pdf", ""))
    if spec.get("click"):
        pg.click(spec["click"])
        pg.wait_for_timeout(200)
    k = spec["kind"]
    y = 0
    if k == "heading":
        y = pg.evaluate("q => __ns.heading(q)", spec["query"])
    elif k == "last_h2":
        y = pg.evaluate("__ns.lastH2()")
    elif k == "selector":
        css = "iframe, img.pdf-standin" if spec["query"] == "iframe" else spec["query"]
        y = pg.evaluate("([c, n]) => __ns.sel(c, n)", [css, spec.get("nth", 0)])
    elif k == "y":
        y = spec["y"] + spec.get("offset", 0)
    y = max(0, (y or 0) - (0 if k == "y" else spec.get("offset", OFFSET)))
    pg.evaluate("y => window.scrollTo(0, y)", y)
    pg.wait_for_timeout(350)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pg.screenshot(path=path, clip={"x": 0, "y": 0, "width": W, "height": H})


def shot_path(k: str) -> str:
    return os.path.join(SHOTS, k + ".png")


def make(which=None, write_map=True, pictures=True) -> dict:
    """Resolve every cue and (re)take the pictures for scripts in `which` (None: all)."""
    from playwright.sync_api import sync_playwright
    scripts = sc.read_scripts()
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            ctx = _context(browser)
            res = Resolver(ctx)
            specs = resolve_all(res, scripts)
            if pictures:
                done = {}
                pg = ctx.new_page()
                for k, spec in specs.items():
                    if which and int(k.split("-")[0]) not in which:
                        continue
                    sig = json.dumps({a: spec.get(a) for a in ("page", "kind", "query", "nth", "offset", "y", "click", "pdf")},
                                     sort_keys=True)
                    if sig in done:
                        os.makedirs(SHOTS, exist_ok=True)
                        shutil.copyfile(done[sig], shot_path(k))
                    else:
                        shoot(pg, spec, shot_path(k))
                        done[sig] = shot_path(k)
        finally:
            browser.close()
    if write_map:
        write_cue_map(scripts, specs)
    return specs


def write_cue_map(scripts: dict, specs: dict) -> None:
    out = ["# Cue map: what each line's picture shows", "",
           "Written by `python screens.py`. Each spoken line gets one 1280x720 picture of the real page. "
           "Lines marked **guess** were matched from a loose cue and are worth a look in `shots/`. "
           "To change one, add it to `screens.json` (see README.md), then run `python screens.py <script number>`.", ""]
    for n, v in sorted(scripts.items()):
        out += [f"## {n}. {v['title']} (`walkthrough-{v['slug']}`)", "",
                "| Line | Starts | Cue(s) | Picture | Notes |", "|---|---|---|---|---|"]
        for x in v["lines"]:
            k = f"{n}-{x['i']:02d}"
            s = specs[k]
            cues = " / ".join(s["cues"]).replace("|", "\\|") or "(none: stays as before)"
            words = " ".join(x["text"].split()[:7]) + "..."
            tag = ("override" if s["override"] else "guess" if s["notes"] else "exact")
            notes = "; ".join(s["notes"]).replace("|", "\\|")
            out.append(f"| {k} | {words} | {cues} | {s['page']}, {describe(s)} | **{tag}**{': ' + notes if notes else ''} |")
        out.append("")
    with open(CUEMAP, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main(argv):
    which = [int(a) for a in argv if a.isdigit()]
    if "--map" in argv:
        make(write_map=True, pictures=False)
    else:
        make(which or None)
    scripts = sc.read_scripts()
    n = sum(len(v["lines"]) for k, v in scripts.items() if not which or k in which)
    print(("cue-map.md written." if "--map" in argv else f"{n} pictures in {SHOTS}; cue-map.md written."))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
