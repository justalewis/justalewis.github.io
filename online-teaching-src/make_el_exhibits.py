#!/usr/bin/env python3
"""Builds the Winter 2027 ENGL&102 Evidence Literacy exhibit pages in online-teaching/exhibits/.

Sources are the live Canvas text saved in online-teaching-src/sources/evidence-literacy/.
Canvas links are removed, Canvas boxes become plain asides, and the narrated videos are
the local copies in online-teaching/media/el-*.mp4.
Also adds the Evidence Literacy link to the nav of every older exhibit page.
Run:  python online-teaching-src/make_el_exhibits.py
"""
import os, re, json, html, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "online-teaching"))
SRC = os.path.join(HERE, "sources", "evidence-literacy")
EX = os.path.join(SITE, "exhibits")

TEMPLATE = open(os.path.join(EX, "asg-consent.html"), encoding="utf8").read()
HEAD_END = TEMPLATE.index('<main id="main">')
HEAD = TEMPLATE[:HEAD_END]
FOOT = TEMPLATE[TEMPLATE.index("</main>"):]

NAV_OLD = '<a href="../course-tour.html">Course tour</a>'
NAV_NEW = NAV_OLD + '<a href="../evidence-literacy.html">Evidence Literacy</a>'


def read(name):
    return open(os.path.join(SRC, name), encoding="utf8").read()


def clean(h):
    h = re.sub(r'<link rel="stylesheet"[^>]*>', "", h)
    h = re.sub(r"<script[^>]*></script>", "", h)
    h = re.sub(r'<a href="https://olympic\.instructure\.com[^"]*"[^>]*>(.*?)</a>', r"\1", h, flags=re.S)
    h = re.sub(r'\sdata-api-[a-z]+="[^"]*"', "", h)
    h = re.sub(r'<span class="screenreader-only"> \(opens in a new tab\)</span>', "", h)
    h = re.sub(r'<a href="([^"]+)" target="_blank">', r'<a href="\1" target="_blank" rel="noopener">', h)
    # Canvas "Your Google Doc" boxes become plain asides
    h = re.sub(r'<div style="border:2px[^"]*">', '<div class="aside">', h)
    h = re.sub(r'<h2 style="[^"]*">(.*?)</h2>', r"<p><strong>\1</strong></p>", h, flags=re.S)
    h = re.sub(r'<p style="[^"]*">', "<p>", h)
    h = re.sub(r'<img [^>]*olympic\.instructure\.com[^>]*>', "", h)
    return h.strip()


def video(slug, label):
    return ""  # videos removed from the site, December 2026
    base = f"../media/el-{slug}"
    tx = os.path.join(SITE, "media", f"el-{slug}.transcript.txt")
    paras = [p.strip() for p in open(tx, encoding="utf8").read().split("\n\n") if p.strip()]
    transcript = '<details><summary>Read the transcript</summary><div class="transcript">' + "".join(
        f"<p>{html.escape(p)}</p>" for p in paras) + "</div></details>"
    return (f'<section class="video-block" aria-label="{html.escape(label)}"><h2>{html.escape(label)}</h2>'
            f'<video controls preload="metadata" aria-label="{html.escape(label)}"><source src="{base}.mp4" type="video/mp4">'
            f'<track kind="captions" src="{base}.vtt" srclang="en" label="English"></video>{transcript}</section>')


def rubric_table(criteria, total):
    rows = []
    for c in criteria:
        levels = "<br>".join(
            f'<strong>{int(r["points"]) if float(r["points"]).is_integer() else r["points"]}</strong> {html.escape(r["description"])}: '
            f'{html.escape(r.get("long_description") or "")}' for r in c["ratings"])
        pts = int(c["points"]) if float(c["points"]).is_integer() else c["points"]
        rows.append(f'<tr><th scope="row">{html.escape(c["description"])}</th><td class="num">{pts}</td><td>{levels}</td></tr>')
    return (f'<h2>Rubric</h2><table><caption>{total} points</caption><thead><tr><th>Criterion</th><th class="num">Points</th>'
            f'<th>What earns them</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def page(fname, title, label, note, body):
    head = HEAD.replace("Informed Consent Plan", title)
    head = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)} | Online Teaching Portfolio</title>", head)
    head = head.replace(NAV_OLD, NAV_NEW) if NAV_NEW not in head else head
    main = (f'<main id="main"><p class="kicker"><a href="../evidence-literacy.html">&lt; ENGL&amp;102: Evidence Literacy</a></p>'
            f'<header class="page-head"><p class="kicker">{html.escape(label)}</p><h1>{title}</h1></header>'
            f'<div class="note">{note}</div>')
    out = head + main + body + FOOT
    open(os.path.join(EX, fname), "w", encoding="utf8", newline="\n").write(out)
    print("wrote", fname)


ASG_NOTE = ('<strong>An assignment sheet and its rubric from my course.</strong> ENGL&amp;102 Evidence Literacy, Winter 2027. '
            'This is what students will see before they start.')
PAGE_NOTE = ('<strong>A course page from my Winter 2027 ENGL&amp;102.</strong> This is what students will see when the quarter opens, '
             'with the Canvas links taken out.')


def main():
    # 1. Welcome page
    w = clean(read("page_Welcome_to_ENGL102_Evidence_Literacy.html"))
    w = re.sub(r"^<h2>.*?</h2>\s*", "", w, count=1, flags=re.S)
    w = w.replace("<h3>", "<h2>").replace("</h3>", "</h2>")
    alt = ("Path of eleven steps from Week 1 to finals week, with the three projects due in Week 3, Week 8 and finals week. "
           "The list below gives every step.")
    w = w.replace('<h2>Your research path</h2>', '<h2>Your research path</h2>', 1)
    # put the path picture after the paragraph that introduces it
    marker = "look for that week on this path.</p>"
    assert marker in w
    w = w.replace(marker, marker + f'\n<figure class="path-fig"><img src="../assets/img/evidence-literacy-path.png" alt="{alt}" width="900" style="max-width:100%;height:auto"></figure>', 1)
    page("welcome-eng102-evidence.html", "Welcome to ENGL&amp;102: Evidence Literacy", "Course page", PAGE_NOTE,
         f'<article class="replica measure">{w}</article>')

    # 2. Week 2 page, with the narrated video
    wk = clean(read("page_Week_2_Lateral_Reading_and_Tracing_a_Claim.html"))
    wk = re.sub(r"^<h2>.*?</h2>\s*", "", wk, count=1, flags=re.S)
    wk = re.sub(r'<div data-e102ev-video="04-lateral-reading">.*?</details></div>',
                video("lateral-reading", "Lateral reading (1:29)"), wk, flags=re.S)
    wk = wk.replace("<h5>", "<h4>").replace("</h5>", "</h4>").replace("<h3>", "<h2>").replace("</h3>", "</h2>")
    page("week2-eng102-evidence.html", "Week 2: Lateral Reading and Tracing a Claim", "Course page", PAGE_NOTE,
         f'<article class="replica measure">{wk}</article>')

    # 3. Lateral Reading Practice
    lr = json.loads(read("rub_Lateral_Reading_Practice.json"))
    body = clean(read("asg_Lateral_Reading_Practice.html"))
    page("asg-lateral-reading.html", "Lateral Reading Practice", "Assignment and rubric", ASG_NOTE,
         f'<article class="replica measure"><p class="label">75 points &middot; due Sunday, January 17 at 11:59 pm</p>{body}'
         f'{rubric_table(lr["rubric"], 75)}</article>')

    # 4. Week 2 discussion
    disc = clean(read("disc_Week_2_Discussion_The_Claim_I_m_Tracing.html"))
    disc_rubric = [
        {"description": "The claim and its trail", "points": 10, "ratings": [
            {"points": 10, "description": "Exceptional", "long_description": "The claim is quoted and sourced, and you show an earlier version and where you found it."},
            {"points": 8, "description": "Proficient", "long_description": "The claim is clear, but the trail stops at the first place you saw it."},
            {"points": 6, "description": "Developing", "long_description": "The claim is vague or has no source."},
            {"points": 0, "description": "Not yet", "long_description": "Not yet present, or not yet doing what this criterion asks."}]},
        {"description": "The question underneath", "points": 8, "ratings": [
            {"points": 8, "description": "Exceptional", "long_description": "A rough question the claim is trying to answer, specific enough to research."},
            {"points": 7, "description": "Proficient", "long_description": "A question that is broad or close to a topic."},
            {"points": 5, "description": "Developing", "long_description": "No question, or a restatement of the claim."},
            {"points": 0, "description": "Not yet", "long_description": "Not yet present, or not yet doing what this criterion asks."}]},
        {"description": "Two replies that test the choice", "points": 7, "ratings": [
            {"points": 7, "description": "Exceptional", "long_description": "Both replies test whether the claim can be traced or researched, or pass along something you found."},
            {"points": 6, "description": "Proficient", "long_description": "One useful reply, or two general ones."},
            {"points": 5, "description": "Developing", "long_description": "Replies agree or praise without testing anything."},
            {"points": 0, "description": "Not yet", "long_description": "Not yet present, or not yet doing what this criterion asks."}]},
    ]
    page("disc-week2-claim.html", "Week 2 Discussion: The Claim I'm Tracing", "Discussion and rubric",
         ASG_NOTE.replace("An assignment sheet and its rubric", "A discussion prompt and its rubric"),
         f'<article class="replica measure"><p class="label">25 points &middot; first post due Thursday, January 14; replies due Sunday, January 17</p>{disc}'
         f'{rubric_table(disc_rubric, 25)}</article>')

    # 5. Project One, with the narrated video
    p1 = json.loads(read("rub_Project_One_Claim_Trace_Research_Proposal.json"))
    body = clean(read("asg_Project_One_Claim_Trace_Research_Proposal.html"))
    page("asg-project1-evidence.html", "Project One: Claim Trace &amp; Research Proposal", "Assignment and rubric", ASG_NOTE,
         f'{video("project-one", "Video guide for Project One")}'
         f'<article class="replica measure"><p class="label">200 points &middot; due Sunday, January 24 at 11:59 pm</p>{body}'
         f'{rubric_table(p1["rubric"], 200)}</article>')

    # 6. AI Output Audit, with the narrated video
    ai = json.loads(read("rub_AI_Output_Audit.json"))
    body = clean(read("asg_AI_Output_Audit.html"))
    page("asg-ai-audit.html", "AI Output Audit", "Assignment and rubric", ASG_NOTE,
         f'{video("ai-output-audit", "Video guide for the AI Output Audit")}'
         f'<article class="replica measure"><p class="label">100 points &middot; due Sunday, February 21 at 11:59 pm</p>{body}'
         f'{rubric_table(ai["rubric"], 100)}</article>')

    # 7. Nav on every older exhibit page and on the syllabus copy
    for f in glob.glob(os.path.join(EX, "*.html")) + glob.glob(os.path.join(SITE, "syllabi", "*.html")):
        s = open(f, encoding="utf8").read()
        old = NAV_OLD if "exhibits" in f else '<a href="../course-tour.html">Course tour</a>'
        if "evidence-literacy.html" in s or old not in s:
            continue
        open(f, "w", encoding="utf8", newline="\n").write(s.replace(old, old + '<a href="../evidence-literacy.html">Evidence Literacy</a>', 1))
        print("nav updated", os.path.basename(f))


if __name__ == "__main__":
    main()
