#!/usr/bin/env python3
"""Shared site chrome for the Online Teaching Portfolio: groups, masthead, breadcrumbs, sample pagers,
the search index and the retrofit that gives every exhibit page the same navigation as the main pages.
Used by build.py and make_el_exhibits.py.
"""
import os, re, json, html, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "online-teaching"))

# Three groups, so the top level of the site stays at three menus plus Find.
GROUPS = [
    ("teaching", "Courses", "The courses I teach and how I build them.", [
        ("philosophy", "Philosophy", "How I set up a week, write rubrics and handle equity and AI."),
        ("course-tour", "Course tour", "Sample Start Here pages, a consent plan, a week of work and a user manual."),
        ("evidence-literacy", "Evidence Literacy", "My Winter 2027 ENGL&102 course and six samples from it."),
        ("syllabi", "Syllabi", "The Fall 2026 ENGL&102 syllabus."),
    ]),
    ("students", "Students", "Keeping in touch, feedback on work and accessibility.", [
        ("rsi", "Being present", "My weekly review and my plan for regular and substantive interaction."),
        ("feedback", "Feedback", "A sample comment, my rubrics and how I use Process Replay."),
        ("design-accessibility", "Access and inclusion", "Captioned videos, extensions and student support."),
    ]),
    ("evidence", "Evidence", "Student survey results, my teaching record and my CV.", [
        ("evidence", "What students say", "Survey results and comments from 28 sections."),
        ("record", "Teaching record", "The certifications I have finished, the sections I have taught, and my awards and grants."),
        ("cv", "CV", "My CV as a web page and a PDF."),
    ]),
]

HOME = ("index", "Home")
ORDER = [HOME[0]] + [s for g in GROUPS for (s, _, _) in g[3]]
INFO = {}   # slug -> dict(label, blurb, group key, group label, pos, count)
for gk, gl, gb, items in GROUPS:
    for n, (slug, label, blurb) in enumerate(items, 1):
        INFO[slug] = dict(label=label, blurb=blurb, gk=gk, gl=gl, pos=n, count=len(items))
INFO["index"] = dict(label="Home", blurb="", gk=None, gl="", pos=0, count=0)

_read_cache = {}


def read_minutes(slug):
    if slug in _read_cache:
        return _read_cache[slug]
    f = os.path.join(HERE, "content", slug + ".html")
    n = 1
    if os.path.exists(f):
        raw = open(f, encoding="utf8").read().partition("\n\n")[2]
        raw = re.sub(r"\{\{[^}]*\}\}", " ", raw)
        txt = re.sub(r"<[^>]+>", " ", raw)
        n = max(1, round(len(txt.split()) / 210))
    _read_cache[slug] = n
    return n


SEARCH_SVG = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5"/>'
              '<path d="M15.5 15.5L21 21"/></svg>')


def masthead(prefix, current=None, group=None):
    """prefix is '' on the main pages and '../' on exhibits. current is a page slug; group is a group key."""
    cur_group = group or (INFO[current]["gk"] if current in INFO else None)
    cur = ' aria-current="page"' if current == "index" else ""
    out = [f'<header class="masthead" id="top"><div class="masthead-inner">'
           f'<a class="wordmark" href="{prefix}index.html"{cur}><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-sprout"/></svg>'
           f'<span><span class="name">Justin Lewis</span><span class="sub">Online teaching portfolio &middot; Olympic College English</span></span></a>'
           f'<nav class="nav" aria-label="Portfolio">']
    for gk, gl, gb, items in GROUPS:
        here = ' data-current="true"' if gk == cur_group else ""
        lis = []
        for slug, label, blurb in items:
            a = ' aria-current="page"' if slug == current else ""
            lis.append(f'<li><a class="mi" href="{prefix}{slug}.html"{a}><strong>{html.escape(label)}</strong>'
                       f'<span>{html.escape(blurb)}</span>' + (f'<em>{read_minutes(slug)} min read</em>' if slug != "cv" else '<em>Page and PDF</em>') + '</a></li>')
        out.append(f'<details class="navgroup"{here}><summary>{html.escape(gl)}</summary>'
                   f'<div class="panel"><p class="panel-lede">{html.escape(gb)}</p><ul>{"".join(lis)}</ul></div></details>')
    out.append(f'<button type="button" class="find-btn" data-find aria-label="Find in the portfolio" aria-haspopup="dialog" aria-keyshortcuts="/ Control+K">'
               f'{SEARCH_SVG}<span>Find</span><kbd aria-hidden="true">/</kbd></button></nav></div>'
               f'<div class="progress" aria-hidden="true"><span></span></div></header>')
    return "".join(out)


def script_tag(prefix):
    return f'<script src="{prefix}assets/nav.js" data-root="{prefix}" defer></script>'


def kicker_for(slug):
    i = INFO[slug]
    return f'{html.escape(i["gl"])}, page {i["pos"]} of {i["count"]}'


def pager(slug):
    k = ORDER.index(slug)
    prev = ORDER[k - 1] if k > 0 else None
    nxt = ORDER[k + 1] if k < len(ORDER) - 1 else None

    def card(s, direction):
        i = INFO[s]
        where = i["gl"] or "Home"
        arrow = "&larr; " if direction == "prev" else ""
        arrow2 = " &rarr;" if direction == "next" else ""
        word = "Previous" if direction == "prev" else "Next"
        return (f'<a rel="{direction}" href="{s}.html"><span class="dir">{word} &middot; {html.escape(where)}</span>'
                f'<span class="ttl">{arrow}{html.escape(i["label"])}{arrow2}</span></a>')
    return ('<nav class="pager" aria-label="Previous and next page">'
            + (card(prev, "prev") if prev else "<span></span>")
            + (card(nxt, "next") if nxt else "<span></span>") + "</nav>")


def map_block():
    cols = []
    for gk, gl, gb, items in GROUPS:
        lis = "".join(f'<li><a href="{s}.html">{html.escape(l)}</a><span>{html.escape(b)}</span></li>' for s, l, b in items)
        cols.append(f'<div class="map-col" id="map-{gk}"><h3>{html.escape(gl)}</h3><p>{html.escape(gb)}</p><ul>{lis}</ul></div>')
    return ('<section class="map" aria-labelledby="map-h"><h2 id="map-h">All the pages</h2>'
            f'<div class="map-grid">{"".join(cols)}</div>'
            '<p class="prose map-tip">Press <kbd>/</kbd> on any page, or use Find in the menu bar, to search all pages and samples.</p></section>')


def slugify(t):
    t = re.sub(r"<[^>]+>", "", html.unescape(t)).lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t or "section"


def ensure_ids(body):
    seen = set(re.findall(r'\bid="([^"]+)"', body))

    def fix(m):
        attrs, inner = m.group(1), m.group(2)
        if "id=" in attrs:
            return m.group(0)
        base = slugify(inner)
        cand, n = base, 2
        while cand in seen:
            cand = f"{base}-{n}"; n += 1
        seen.add(cand)
        return f'<h2 id="{cand}"{attrs}>{inner}</h2>'
    return re.sub(r"<h2([^>]*)>(.*?)</h2>", fix, body, flags=re.S)


def wrap_tables(s):
    if "table-wrap" in s:
        return s
    s = re.sub(r"<table\b", '<div class="table-wrap" tabindex="0" role="region" aria-label="Table, scrolls sideways on narrow screens"><table', s)
    return s.replace("</table>", "</table></div>")


# ---------------------------------------------------------------- exhibits

def parent_of(text):
    m = re.search(r'<nav class="crumbs"[^>]*data-parent="([a-z-]+)"', text)
    if m:
        return m.group(1)
    m = re.search(r'<main id="main"><p class="kicker"><a href="\.\./([a-z-]+)\.html">&lt;', text)
    return m.group(1) if m else None


def sample_order(parent):
    f = os.path.join(HERE, "content", parent + ".html")
    raw = open(f, encoding="utf8").read() if os.path.exists(f) else ""
    seen = []
    for h in re.findall(r'href="((?:exhibits|syllabi)/[a-z0-9-]+\.html)"', raw):
        if h not in seen:
            seen.append(h)
    return seen


def retrofit():
    files = sorted(glob.glob(os.path.join(SITE, "exhibits", "*.html")) + glob.glob(os.path.join(SITE, "syllabi", "*.html")))
    info = {}
    for f in files:
        t = open(f, encoding="utf8").read()
        info[f] = (parent_of(t), t)
    for f in files:
        parent, t = info[f]
        if not parent or parent not in INFO:
            print("no parent for", os.path.basename(f)); continue
        rel = ("exhibits/" if os.sep + "exhibits" + os.sep in f else "syllabi/") + os.path.basename(f)
        g = INFO[parent]
        title_m = re.search(r"<h1>(.*?)</h1>", t, flags=re.S)
        title = title_m.group(1) if title_m else os.path.basename(f)
        t = re.sub(r'<header class="masthead"[^>]*>.*?</header>', lambda m: masthead("../", None, g["gk"]), t, count=1, flags=re.S)
        crumbs = (f'<nav class="crumbs" aria-label="Breadcrumb" data-parent="{parent}"><ol>'
                  f'<li><a href="../index.html">Home</a></li>'
                  f'<li><a href="../index.html#map-{g["gk"]}">{html.escape(g["gl"])}</a></li>'
                  f'<li><a href="../{parent}.html">{html.escape(g["label"])}</a></li>'
                  f'<li aria-current="page">{re.sub(r"<[^>]+>", "", title)}</li></ol></nav>')
        t = re.sub(r'<nav class="crumbs"[^>]*>.*?</nav>', crumbs, t, count=1, flags=re.S) if 'class="crumbs"' in t else \
            re.sub(r'(<main id="main">)<p class="kicker"><a href="\.\./[a-z-]+\.html">&lt;[^<]*</a></p>', lambda m: m.group(1) + crumbs, t, count=1)
        # sample pager
        t = re.sub(r'<nav class="pager samples".*?</nav>', "", t, flags=re.S)
        sibs = [h for h in sample_order(parent) if os.path.exists(os.path.join(SITE, h))]
        pg = ""
        if rel in sibs:
            k = sibs.index(rel)

            def lab(h):
                tt = open(os.path.join(SITE, h), encoding="utf8").read()
                mm = re.search(r"<h1>(.*?)</h1>", tt, flags=re.S)
                return re.sub(r"<[^>]+>", "", mm.group(1)) if mm else h
            left = (f'<a rel="prev" href="../{sibs[k-1]}"><span class="dir">Previous sample</span><span class="ttl">&larr; {lab(sibs[k-1])}</span></a>' if k > 0 else "<span></span>")
            right = (f'<a rel="next" href="../{sibs[k+1]}"><span class="dir">Next sample</span><span class="ttl">{lab(sibs[k+1])} &rarr;</span></a>' if k < len(sibs) - 1 else "<span></span>")
            pg = (f'<nav class="pager samples" aria-label="Samples on {html.escape(g["label"])}">{left}{right}</nav>'
                  f'<p class="back-to"><a href="../{parent}.html">Back to {html.escape(g["label"])}</a>' + (f' ({"syllabus" if parent == "syllabi" else "sample"} {k+1} of {len(sibs)})' if len(sibs) > 1 else "") + '</p>')
        t = t.replace("</main>", pg + "</main>", 1) if "</main>" in t else t
        t = wrap_tables(t)
        if "assets/nav.js" not in t:
            t = t.replace("</body>", script_tag("../") + "</body>", 1)
        open(f, "w", encoding="utf8", newline="\n").write(t)
        print("retrofitted", os.path.basename(f))


# ---------------------------------------------------------------- search index

def _plain(s):
    s = re.sub(r"<head>.*?</head>", " ", s, flags=re.S)
    s = re.sub(r'<a class="skip".*?</a>', " ", s, flags=re.S)
    s = re.sub(r'<section class="map".*?</section>', " ", s, flags=re.S)
    s = re.sub(r"<svg.*?</svg>", " ", s, flags=re.S)
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
    s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r'<header class="masthead".*?</header>', " ", s, flags=re.S)
    s = re.sub(r"<footer.*?</footer>", " ", s, flags=re.S)
    s = re.sub(r'<div class="transcript">.*?</div>', " ", s, flags=re.S)
    s = re.sub(r"<nav\b.*?</nav>", " ", s, flags=re.S)
    return s


def build_index():
    docs = []
    files = [os.path.join(SITE, s + ".html") for s in ORDER] + sorted(glob.glob(os.path.join(SITE, "exhibits", "*.html"))) + sorted(glob.glob(os.path.join(SITE, "syllabi", "*.html")))
    for f in files:
        if not os.path.exists(f):
            continue
        raw = open(f, encoding="utf8").read()
        rel = os.path.relpath(f, SITE).replace(os.sep, "/")
        slug = os.path.splitext(os.path.basename(f))[0]
        is_page = "/" not in rel
        body = _plain(raw)
        mm = re.search(r"<h1[^>]*>(.*?)</h1>", body, flags=re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", mm.group(1))).strip() if mm else slug
        if slug == "index":
            title = "Home"
        d = re.search(r'<meta name="description" content="([^"]*)"', raw)
        note = re.search(r'<div class="note">(.*?)</div>', body, flags=re.S)
        desc = html.unescape(d.group(1)) if d else (html.unescape(re.sub(r"<[^>]+>", " ", note.group(1))).strip() if note else "")
        heads = []
        for m in re.finditer(r'<h2[^>]*\bid="([^"]+)"[^>]*>(.*?)</h2>', body, flags=re.S):
            ht = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
            if ht and not ht.lower().startswith(("walkthrough", "video")) and ht.lower() != "continue":
                heads.append([ht, m.group(1)])
        text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))).strip()
        if is_page and slug in INFO:
            grp, kind = INFO[slug]["gl"] or "Home", "Page"
        else:
            parent = parent_of(raw)
            grp = INFO[parent]["gl"] if parent in INFO else ""
            kind = "Syllabus" if rel.startswith("syllabi/") else "Sample"
            if parent in INFO:
                desc = desc or ""
                desc = f"{INFO[parent]['label']}: " + desc if desc else INFO[parent]["label"]
        docs.append({"t": title, "u": rel, "g": grp, "k": kind, "d": desc[:220], "h": heads, "x": text[:6000]})
    out = os.path.join(SITE, "assets", "search-index.js")
    open(out, "w", encoding="utf8", newline="\n").write("window.OT_INDEX=" + json.dumps(docs, ensure_ascii=False, separators=(",", ":")) + ";")
    print("search index:", len(docs), "documents,", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    retrofit()
    build_index()
