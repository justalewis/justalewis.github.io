"""Read ../scripts/narration-scripts.md (never modified) into videos, lines and cues.

    python scripts.py            # list the videos and how many lines each has
    python scripts.py 3          # print every line of video 3 with its cues

Rules (from the script file's own header):
  * a heading "## N. Title (about 2 min)  `walkthrough-slug`" starts a video;
  * every blank-line-separated paragraph that has spoken words is one numbered line (one take);
  * [square brackets] are screen cues for the narrator, never spoken. A paragraph that is only a cue
    belongs to the next spoken line; a cue in the middle of a paragraph is kept as an inline cue;
  * the marker ◆ means "author to confirm". It is stripped from the spoken text and captions, and
    kept in `display` so the recorder can highlight it.
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("NARRATION_SCRIPTS") or os.path.join(HERE, "..", "scripts", "narration-scripts.md")
MARK = "◆"

_HEAD = re.compile(r"^## (\d+)\. (.*?)\s+`walkthrough-([\w-]+)`\s*$")
_CUE = re.compile(r"\[([^\]]*)\]")


def _tidy(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", s)


def strip_mark(s: str) -> str:
    """Spoken/caption text: the confirm marker and the space after it removed."""
    return _tidy(re.sub(MARK + r"\s*", "", s))


def read_scripts() -> dict:
    """{n: {"n", "title", "slug", "length", "lines": [{"i", "text", "display", "confirm", "cues_before", "cues_inline"}]}}"""
    with open(SRC, encoding="utf-8-sig") as f:
        raw = f.read().replace("\r\n", "\n")
    out = {}
    for part in re.split(r"^(?=## )", raw, flags=re.M):
        first, _, body = part.partition("\n")
        m = _HEAD.match(first.strip())
        if not m:
            continue
        n, title, slug = int(m.group(1)), m.group(2).strip(), m.group(3)
        length = ""
        t = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", title)
        if t:
            title, length = t.group(1).strip(), t.group(2).strip()
        body = re.split(r"^---\s*$", body, maxsplit=1, flags=re.M)[0]
        lines, pending = [], []
        for block in re.split(r"\n\s*\n", body):
            block = _tidy(block)
            if not block:
                continue
            pieces = re.split(r"(\[[^\]]*\])", block)
            lead, inline, spoken, seen_text = [], [], [], False
            for p in pieces:
                cm = _CUE.fullmatch(p) if p.startswith("[") else None
                if cm:
                    (inline if seen_text else lead).append(cm.group(1).strip())
                elif p.strip():
                    seen_text = True
                    spoken.append(p)
            if not seen_text:
                pending += lead
                continue
            display = _tidy(" ".join(spoken))
            lines.append({"i": len(lines) + 1, "text": strip_mark(display), "display": display,
                          "confirm": MARK in display, "cues_before": pending + lead, "cues_inline": inline})
            pending = []
        out[n] = {"n": n, "title": title, "slug": slug, "length": length, "lines": lines, "trailing_cues": pending}
    return out


def transcript(n: int, texts: list) -> str:
    return "\n\n".join(texts) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    s = read_scripts()
    want = [int(a) for a in sys.argv[1:] if a.isdigit()]
    if not want:
        total = 0
        for n, v in sorted(s.items()):
            c = sum(x["confirm"] for x in v["lines"])
            total += len(v["lines"])
            print(f"{n:>2}. {v['title']:<24} walkthrough-{v['slug']:<22} {len(v['lines']):>2} lines"
                  f"  ({sum(len(x['text'].split()) for x in v['lines'])} words, {c} to confirm)")
        print(f"{len(s)} scripts, {total} lines")
    for n in want:
        v = s[n]
        for x in v["lines"]:
            print(f"\n{n}-{x['i']:02d}  cues: {x['cues_before']}  inline: {x['cues_inline']}\n     {x['display']}")
