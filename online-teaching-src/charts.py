"""Evaluation charts for evidence.html, built from sources/evals-*.csv (section-level means only)."""
import csv, os, html
HERE = os.path.dirname(os.path.abspath(__file__))

# (item_text prefix, short label, group)
ITEMS = [
    ("The Syllabus", "Syllabus on day one", "The course is clear"),
    ("I was told in writing", "Grading in writing", "The course is clear"),
    ("Assignments and tests", "Work returned on time", "Work comes back"),
    ("The instructor gave feedback", "Feedback helpful", "Work comes back"),
    ("Instructor interactions", "Interactions helpful", "Students can reach me"),
    ("The instructor was available for individual", "Available for help", "Students can reach me"),
    ("I felt free", "Free to ask", "Students can reach me"),
    ("Presented materials", "Materials clear", "The course teaches"),
    ("Activities helped", "Activities build skills", "The course teaches"),
    ("The instructor used discussion", "Discussion aids learning", "The course teaches"),
]
TERMS = ["Spring 2022", "Fall 2022", "Winter 2023", "Spring 2023", "Fall 2023", "Winter 2024", "Spring 2024", "Fall 2024"]
TERM_ORDER = {t: i for i, t in enumerate(TERMS)}

def _load():
    sec = {r["section_class_nbr"]: r for r in csv.DictReader(open(os.path.join(HERE, "sources", "evals-data.csv"), encoding="utf-8"))}
    rows = list(csv.DictReader(open(os.path.join(HERE, "sources", "evals-items-long.csv"), encoding="utf-8")))
    return sec, rows

def _term(r): return r["term"].split(" (")[0]
def _mode(s):
    m = s["modality_schedule"]
    if m.startswith("On-line") or m.startswith("Online Asynchronous"): return "online"
    if m.startswith("Hybrid"): return "hybrid"
    return "unknown"

def _short_course(c): return c.replace("ENGL&", "ENGL&")

def _wmean(rows):
    w = sum(float(r["n_answering"]) for r in rows if float(r["mean"]) > 0)
    if not w: return None
    return sum(float(r["n_answering"]) * float(r["mean"]) for r in rows if float(r["mean"]) > 0) / w

def data():
    sec, rows = _load()
    out = {"cells": {}, "online_secs": [], "dumb": [], "terms": []}
    sel = {}
    for r in rows:
        for k, (pre, lab, grp) in enumerate(ITEMS):
            if r["item_text"].startswith(pre):
                sel[(r["section"], k)] = r
    online = [s for s in sec.values() if _mode(s) == "online"]
    online.sort(key=lambda s: (TERM_ORDER[s["term"].split(" (")[0]], s["course"], s["section_class_nbr"]))
    out["online_secs"] = online
    out["cells"] = {(s["section_class_nbr"], k): sel[(s["section_class_nbr"], k)] for s in online for k in range(len(ITEMS))}
    for k, (pre, lab, grp) in enumerate(ITEMS):
        on = [sel[(s["section_class_nbr"], k)] for s in sec.values() if _mode(s) == "online"]
        hy = [sel[(s["section_class_nbr"], k)] for s in sec.values() if _mode(s) == "hybrid"]
        out["dumb"].append((lab, _wmean(on), _wmean(hy)))
    for t in TERMS:
        ss = [s for s in sec.values() if s["term"].startswith(t)]
        n = sum(int(s["n_respondents"]) for s in ss)
        enr = sum(int(s["enrolled"]) for s in ss)
        # respondent-weighted mean of the section means
        tot = sum(int(s["n_respondents"]) * float(s["mean_of_item_means"]) for s in ss)
        out["terms"].append((t, len(ss), n, enr, tot / n))
    return out

def _cls(v):
    if v == 0: return "na"
    if v >= 4.995: return "c5"
    if v >= 4.9: return "c4"
    if v >= 4.5: return "c3"
    return "c2"

def heat():
    d = data()
    groups = []
    for k, (_, lab, grp) in enumerate(ITEMS):
        if groups and groups[-1][0] == grp: groups[-1][1] += 1
        else: groups.append([grp, 1])
    h = ['<div class="table-wrap" tabindex="0" role="region" aria-label="Heat table of ratings for each online section, scrolls sideways on narrow screens">',
         '<table class="heat"><caption>Mean rating for each of my 16 online sections on the ten items that apply to an online class (5 is the top of the scale)</caption><thead><tr><th rowspan="2" scope="col">Section</th>']
    for g, n in groups: h.append(f'<th colspan="{n}" scope="colgroup" class="grp">{html.escape(g)}</th>')
    h.append('</tr><tr>')
    for _, lab, _g in ITEMS: h.append(f'<th scope="col" class="it"><span>{html.escape(lab)}</span></th>')
    h.append('</tr></thead><tbody>')
    vals = []
    low = (9, None)
    for s in d["online_secs"]:
        t = s["term"].split(" (")[0]
        h.append(f'<tr><th scope="row">{t}<small>{html.escape(s["course"])}, {s["n_respondents"]} responses</small></th>')
        for k in range(len(ITEMS)):
            r = d["cells"][(s["section_class_nbr"], k)]
            v = float(r["mean"])
            if v == 0:
                h.append('<td class="na" title="Everyone answered N/A">n/a</td>')
            else:
                vals.append(v)
                if v < low[0]: low = (v, (t, s["course"], ITEMS[k][1], r["n_answering"]))
                h.append(f'<td class="{_cls(v)}" title="{html.escape(ITEMS[k][1])}: {v:.2f} from {r["n_answering"]} students">{v:.2f}</td>')
        h.append('</tr>')
    h.append('</tbody></table></div>')
    n = len(vals)
    top = sum(1 for v in vals if v >= 4.9)
    five = sum(1 for v in vals if v >= 4.995)
    stats = dict(n=n, top=top, five=five, low=low)
    return "\n".join(h), stats

def dumbbell():
    d = data()["dumb"]
    d = sorted(d, key=lambda x: (x[1] - x[2]))
    W, left, right, rowh, top = 720, 200, 40, 34, 36
    lo, hi = 4.6, 5.0
    x = lambda v: left + (v - lo) / (hi - lo) * (W - left - right)
    H = top + rowh * len(d) + 40
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="dbt dbd" xmlns="http://www.w3.org/2000/svg">',
         '<title id="dbt">Online and hybrid ratings on ten items</title>',
         '<desc id="dbd">For each of ten evaluation items, a green dot shows the online mean and a gold dot shows the hybrid mean. All means fall between 4.7 and 5.0 except online discussion at 4.72.</desc>']
    for t in (4.6, 4.7, 4.8, 4.9, 5.0):
        s.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top-10}" y2="{H-34}" class="grid"/><text x="{x(t):.1f}" y="{H-14}" text-anchor="middle" class="ax">{t:.1f}</text>')
    s.append(f'<text x="{left}" y="16" class="ax" >Axis starts at 4.6, not 1, because nearly every score is near the top</text>')
    for i, (lab, on, hy) in enumerate(d):
        y = top + rowh * i + rowh / 2
        s.append(f'<text x="{left-12}" y="{y+4:.1f}" text-anchor="end" class="lab">{html.escape(lab)}</text>')
        a, b = sorted((on, hy))
        s.append(f'<line x1="{x(a):.1f}" x2="{x(b):.1f}" y1="{y}" y2="{y}" class="bar"/>')
        s.append(f'<circle cx="{x(hy):.1f}" cy="{y}" r="7" class="hy"><title>Hybrid {hy:.2f}</title></circle>')
        s.append(f'<circle cx="{x(on):.1f}" cy="{y}" r="7" class="on"><title>Online {on:.2f}</title></circle>')
        if lab.startswith("Discussion"):
            s.append(f'<text x="{x(on)+12:.1f}" y="{y-10}" class="note">{on:.2f} online · {hy:.2f} hybrid</text>')
    s.append('</svg>')
    return "\n".join(s)

def terms():
    d = data()["terms"]
    W, H, l, r, t, b = 720, 300, 56, 20, 24, 56
    lo, hi = 4.8, 5.0
    xs = lambda i: l + (i + .5) * (W - l - r) / len(d)
    ys = lambda v: t + (hi - v) / (hi - lo) * (H - t - b)
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="tmt tmd" xmlns="http://www.w3.org/2000/svg">',
         '<title id="tmt">Mean rating by term</title>',
         '<desc id="tmd">Eight terms from Spring 2022 to Fall 2024. Each dot is a term, sized by how many students responded. Means run from 4.86 to 4.98.</desc>']
    for v in (4.8, 4.85, 4.9, 4.95, 5.0):
        s.append(f'<line x1="{l}" x2="{W-r}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" class="grid"/><text x="{l-8}" y="{ys(v)+4:.1f}" text-anchor="end" class="ax">{v:.2f}</text>')
    pts = " ".join(f"{xs(i):.1f},{ys(m):.1f}" for i, (_, _, _, _, m) in enumerate(d))
    s.append(f'<polyline points="{pts}" class="line"/>')
    for i, (tm, ns, n, enr, m) in enumerate(d):
        rad = 4 + n ** .5 * 1.1
        s.append(f'<circle cx="{xs(i):.1f}" cy="{ys(m):.1f}" r="{rad:.1f}" class="on"><title>{tm}: {m:.2f}, {n} of {enr} students responded</title></circle>')
        s.append(f'<text x="{xs(i):.1f}" y="{ys(m)-rad-6:.1f}" text-anchor="middle" class="lab">{m:.2f}</text>')
        a, bq = tm.split(" ")
        s.append(f'<text x="{xs(i):.1f}" y="{H-32}" text-anchor="middle" class="ax">{a}</text><text x="{xs(i):.1f}" y="{H-16}" text-anchor="middle" class="ax">{bq}</text>')
    s.append('</svg>')
    return "\n".join(s)

if __name__ == "__main__":
    hm, st = heat()
    print(st)
    for lab, on, hy in data()["dumb"]: print(lab, round(on, 2), round(hy, 2))
    for t in data()["terms"]: print(t)
