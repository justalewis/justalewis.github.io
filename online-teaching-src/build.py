#!/usr/bin/env python3
"""Builds the Online Teaching Portfolio pages from content/*.html fragments.

Run from anywhere:  python online-teaching-src/build.py
Each fragment starts with header lines (title:, desc:, kicker:, h1:, lede:) then a blank line, then the body HTML.
Markers in the body:
  {{i:book}}            inline icon from the sprite
  {{ico:book:sage}}     round icon chip (sage, sky or blush)
  {{video}}             walkthrough video block; renders only if media/walkthrough-<slug>.mp4 exists
"""
import os, re, html, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "online-teaching"))

PAGES = [  # slug, file, nav label
    ("index", "index.html", "Home"),
    ("philosophy", "philosophy.html", "Philosophy"),
    ("course-tour", "course-tour.html", "Course tour"),
    ("evidence-literacy", "evidence-literacy.html", "Evidence Literacy"),
    ("rsi", "rsi.html", "Being present"),
    ("feedback", "feedback.html", "Feedback"),
    ("design-accessibility", "design-accessibility.html", "Access & inclusion"),
    ("syllabi", "syllabi.html", "Syllabi"),
    ("evidence", "evidence.html", "Students say"),
    ("record", "record.html", "Record"),
    ("cv", "cv.html", "CV"),
]

# 24x24 hand-drawn-feeling line icons, stroke set in CSS
ICONS = {
 "book": '<path d="M3 5.6c3-1.2 6-.8 9 1 3-1.8 6-2.2 9-1v12.8c-3-1.2-6-.8-9 1-3-1.8-6-2.2-9-1z"/><path d="M12 6.6v12.8"/>',
 "pencil": '<path d="M4 20l1-4.2L16.3 4.5a2.1 2.1 0 0 1 3 3L8 18.8z"/><path d="M14.6 6.3l3.1 3.1"/>',
 "speech": '<path d="M4.5 5h15a1.5 1.5 0 0 1 1.5 1.5v8a1.5 1.5 0 0 1-1.5 1.5H11l-4.2 3.6V16H4.5A1.5 1.5 0 0 1 3 14.5v-8A1.5 1.5 0 0 1 4.5 5z"/><path d="M8 9.5h8M8 12.5h5"/>',
 "lamp": '<path d="M12 3a6 6 0 0 0-3.4 10.9c.6.5 1 1.2 1 2.1h4.8c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/><path d="M9.5 18.5h5M10.5 21h3"/>',
 "cup": '<path d="M5 9.5h11v4.5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 10.5h1.4a2.3 2.3 0 0 1 0 4.6H16"/><path d="M8.5 3.5c0 1.2 1 1.3 1 2.5M12.5 3.5c0 1.2 1 1.3 1 2.5"/>',
 "sprout": '<path d="M12 21v-9"/><path d="M12 12.5C12 8.5 9 6 4.5 6 4.5 10 7.5 12.5 12 12.5z"/><path d="M12 14.5c0-3 2.4-5.2 6.5-5.2 0 3.6-2.6 5.2-6.5 5.2z"/>',
 "mail": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3.5 7l8.5 6.5L20.500 7"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.2 1.8"/>',
 "calendar": '<rect x="4" y="5" width="16" height="15" rx="2.5"/><path d="M4 10h16M8.5 3v4M15.5 3v4"/>',
 "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
 "play": '<circle cx="12" cy="12" r="9"/><path d="M10 8.6v6.8l5.8-3.4z"/>',
 "doc": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
 "compass": '<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2 5.2-5.2 2 2-5.2z"/>',
 "window": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 9.500h18"/><circle cx="6.200" cy="7.200" r=".5"/><circle cx="8.600" cy="7.200" r=".5"/>',
 "heart": '<path d="M12 20s-7-4.4-7-9.800A3.900 3.900 0 0 1 12 8a3.900 3.900 0 0 1 7 2.200C19 15.600 12 20 12 20z"/>',
 "eye": '<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/><circle cx="12" cy="12" r="2.800"/>',
 "download": '<path d="M12 4v11M7.500 10.500L12 15l4.500-4.500M5 20h14"/>',
 "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
 "arrow-left": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
 "award": '<circle cx="12" cy="9" r="5.500"/><path d="M9 13.600L8 21l4-2 4 2-1-7.400"/>',
 "cap": '<path d="M2 9.500l10-5 10 5-10 5z"/><path d="M6 12v4.500c0 1.500 2.800 3 6 3s6-1.500 6-3V12M22 9.500v5"/>',
 "key": '<circle cx="8" cy="12" r="3.500"/><path d="M11.500 12H21M17 12v3M20 12v2"/>',
 "people": '<circle cx="9" cy="8.500" r="3"/><path d="M3 19c0-3.200 2.700-5.500 6-5.500s6 2.300 6 5.500"/><path d="M16 6.200a3 3 0 0 1 0 5.600M18 14c2 .6 3 2.300 3 5"/>',
 "pin": '<path d="M12 21s-6.500-5.800-6.500-11a6.500 6.500 0 0 1 13 0c0 5.200-6.500 11-6.500 11z"/><circle cx="12" cy="10" r="2.300"/>',
 "feather": '<path d="M20 4c-8 0-13 4.500-13 11l-3 5M7 15h7c3 0 5-3 6-11z"/>',
}

def sprite():
    syms = "".join(f'<symbol id="i-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in ICONS.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>{syms}</defs></svg>'

def ic(name, cls="ic"):
    return f'<svg class="{cls}" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'

def transcript_macro(name):
    f = os.path.join(SITE, "media", name + ".transcript.txt")
    lines = [l.strip() for l in open(f, encoding="utf8").read().splitlines() if l.strip()]
    return '<details><summary>Read the transcript</summary><div class="transcript">' + "".join(f"<p>{html.escape(l)}</p>" for l in lines) + "</div></details>"

def expand(body):
    body = re.sub(r"\{\{transcript:([a-z0-9-]+)\}\}", lambda m: transcript_macro(m.group(1)), body)
    body = re.sub(r"\{\{ico:([a-z-]+):([a-z]+)\}\}", lambda m: f'<span class="ico {m.group(2) if m.group(2)!="sage" else ""}">{ic(m.group(1))}</span>', body)
    body = re.sub(r"\{\{i:([a-z-]+)\}\}", lambda m: ic(m.group(1)), body)
    return body

def nav(current):
    out = []
    for slug, f, label in PAGES:
        cls = ' class="cv"' if slug == "cv" else ""
        cur = ' aria-current="page"' if slug == current else ""
        out.append(f'<a href="{f}"{cls}{cur}>{html.escape(label)}</a>')
    return "".join(out)

def parse(path):
    raw = open(path, encoding="utf8").read()
    head, _, body = raw.partition("\n\n")
    meta = {}
    for line in head.splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, body.strip()

def video_block(slug, meta):
    mp4 = os.path.join(SITE, "media", f"walkthrough-{slug}.mp4")
    if not os.path.exists(mp4):
        return ""
    vtt = f"media/walkthrough-{slug}.vtt"
    tx = os.path.join(SITE, "media", f"walkthrough-{slug}.transcript.txt")
    transcript = ""
    if os.path.exists(tx):
        paras = [p.strip() for p in open(tx, encoding="utf8").read().split("\n\n") if p.strip()]
        transcript = '<details><summary>Read the transcript</summary><div class="transcript">' + "".join(f"<p>{html.escape(p)}</p>" for p in paras) + "</div></details>"
    cap = f'<track kind="captions" src="{vtt}" srclang="en" label="English">' if os.path.exists(os.path.join(SITE, vtt)) else ""
    label = html.escape(meta.get("video", "Walkthrough video"))
    return (f'<section class="video-block" aria-labelledby="vid-h"><h2 id="vid-h">{ic("play")} {label}</h2>'
            f'<video controls preload="metadata" aria-label="{label}"><source src="media/walkthrough-{slug}.mp4" type="video/mp4">{cap}</video>{transcript}</section>')

def page(i, slug, fname, label):
    src = os.path.join(HERE, "content", f"{slug}.html")
    meta, body = parse(src)
    title = html.escape(meta["title"])
    desc = html.escape(meta.get("desc", ""), quote=True)
    n = f"{i+1:02d} / {len(PAGES)}"
    prev = PAGES[i-1] if i > 0 else None
    nxt = PAGES[i+1] if i < len(PAGES)-1 else None
    pager = '<nav class="pager" aria-label="Page navigation">'
    pager += (f'<a href="{prev[1]}">{ic("arrow-left")} {html.escape(prev[2])}</a>' if prev else "<span></span>")
    pager += (f'<a href="{nxt[1]}">{html.escape(nxt[2])} {ic("arrow")}</a>' if nxt else "<span></span>")
    pager += "</nav>"
    body = body.replace("{{video}}", video_block(slug, meta))
    body = expand(body)
    if meta.get("raw") == "yes":
        head_html = ""
    else:
        head_html = (f'<header class="page-head"><p class="kicker">Page {n}</p>'
                     f'<h1>{meta["h1"]}</h1>' + (f'<p class="lede">{meta["lede"]}</p>' if meta.get("lede") else "") + '</header>')
    out = f'''<!doctype html>
<html lang="en"><head><meta name="robots" content="noindex,nofollow"><script src="assets/gate.js"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Justin Lewis, Online Teaching Portfolio</title>
<meta name="description" content="{desc}"><link rel="icon" href="assets/favicon.svg"><link rel="stylesheet" href="assets/ot.css"></head>
<body>{sprite()}<a class="skip" href="#main">Skip to content</a>
<header class="masthead"><div class="masthead-inner"><a class="wordmark" href="index.html">{ic("sprout")}<span><span class="name">Justin Lewis</span><span class="sub">Online teaching portfolio &middot; Olympic College English</span></span></a>
<nav class="nav" aria-label="Portfolio">{nav(slug)}</nav></div></header>
<main id="main">{head_html}{body}{pager}</main>
<footer class="foot"><div><span>Justin Lewis &middot; English, Olympic College &middot; <a href="mailto:justalewis1@gmail.com">justalewis1@gmail.com</a></span><span><a href="../index.html">The Receptaculum</a></span></div></footer>
</body></html>
'''
    open(os.path.join(SITE, fname), "w", encoding="utf8", newline="\n").write(out)
    return fname

def main():
    for i, (slug, fname, label) in enumerate(PAGES):
        if not os.path.exists(os.path.join(HERE, "content", f"{slug}.html")):
            print("skip (no content yet):", slug); continue
        print("built", page(i, slug, fname, label))
    # inclusive.html now lives inside the Access & inclusion page; keep a redirect so old links work
    stub = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow">'
            '<meta http-equiv="refresh" content="0; url=design-accessibility.html#inclusion"><title>Moved</title></head>'
            '<body><p>This page moved to <a href="design-accessibility.html#inclusion">Access and inclusion</a>.</p></body></html>')
    open(os.path.join(SITE, "inclusive.html"), "w", encoding="utf8", newline="\n").write(stub)

if __name__ == "__main__":
    main()
