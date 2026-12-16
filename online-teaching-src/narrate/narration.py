"""Saving, cleaning and cutting the recorded takes.

One take per numbered script line, keyed "3-04" (video 3, line 4).

    takes/raw/3-04.webm   the take as the browser recorded it
    takes/3-04.wav        cleaned up: key clicks cut, silence trimmed, loudness evened out, 48 kHz mono
    takes/edits.json      lines reworded in the recorder ({key: text}); the caption uses the reworded text

Set NARRATION_DIR to keep takes somewhere else.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("NARRATION_DIR") or os.path.join(HERE, "takes")
RAW = os.path.join(DIR, "raw")
EDITS = os.path.join(DIR, "edits.json")
RATE = 48000
KEY = re.compile(r"^(\d{1,2})-(\d{2})$")
SQUEEZE_OVER, SQUEEZE_TO = 0.9, 0.4        # a pause inside a line longer than this is cut down to this (seconds)
SILENT = ("This take is completely silent: the browser got no sound at all from the microphone. Pick another one "
          "from the Microphone menu at the top and watch the green bar move when you talk. If none works, open "
          "your computer's microphone privacy settings, allow your browser, and reload the page.")

# Cleaning a take: cut the first 0.08 s and last 0.2 s (the click of the key that started and stopped it), trim
# silence at both ends but keep 0.12 s, then bring every take to the same loudness.
_CLEAN = ("highpass=f=70,"
          "atrim=start=0.08,asetpts=N/SR/TB,"
          "areverse,atrim=start=0.2,asetpts=N/SR/TB,"
          "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.12:detection=peak,"
          "areverse,"
          "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.12:detection=peak,"
          "loudnorm=I=-18:LRA=7:TP=-2")


def key(n: int, i: int) -> str:
    return f"{n}-{i:02d}"


def wav_path(k: str) -> str:
    return os.path.join(DIR, k + ".wav")


def raw_path(k: str) -> str:
    return os.path.join(RAW, k + ".webm")


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def seconds(path: str) -> float:
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def load_edits() -> dict:
    try:
        with open(EDITS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_edit(k: str, text: str, original: str) -> None:
    """Keep a reworded line; saving the script's own wording (or nothing) removes the edit."""
    edits = load_edits()
    text = " ".join(text.split())
    if not text or text == original:
        edits.pop(k, None)
    else:
        edits[k] = text
    os.makedirs(DIR, exist_ok=True)
    with open(EDITS, "w", encoding="utf-8") as f:
        json.dump(edits, f, indent=1, ensure_ascii=False, sort_keys=True)


def _levels(path: str) -> dict:
    """Mean and peak level of a file, in dB (ffmpeg volumedetect)."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    out = {}
    for name in ("mean_volume", "max_volume"):
        m = re.search(name + r": (-?[\d.]+|-inf) dB", r.stderr)
        if m:
            out[name] = -120.0 if m.group(1) == "-inf" else float(m.group(1))
    return out


def save_take(k: str, data: bytes) -> dict:
    """Save a take from the recorder, clean it up, and say how it came out."""
    if not KEY.match(k):
        raise ValueError(f"bad line key {k!r}")
    os.makedirs(RAW, exist_ok=True)
    raw = raw_path(k)
    with open(raw, "wb") as f:
        f.write(data)
    levels = _levels(raw)
    out = wav_path(k)
    tmp = out + ".tmp.wav"
    r = subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-af", _CLEAN,
                        "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", tmp], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "ffmpeg failed")
    os.replace(tmp, out)
    secs = seconds(out)
    warnings = []
    if levels.get("max_volume", -120) <= -85:          # digital silence: keep nothing but the raw file
        os.remove(out)
        return {"seconds": None, "mean_db": levels.get("mean_volume"), "peak_db": levels.get("max_volume"),
                "warnings": [SILENT]}
    if levels.get("max_volume", -120) > -0.5:
        warnings.append("The take clipped (too loud). Move back from the mic a little, or turn its level down.")
    if levels.get("mean_volume", -120) < -55 or secs < 0.4:
        warnings.append("I can barely hear anything in this take. Check that the right microphone is picked.")
    return {"seconds": round(secs, 2), "mean_db": levels.get("mean_volume"), "peak_db": levels.get("max_volume"),
            "warnings": warnings}


def delete_take(k: str) -> None:
    for p in (wav_path(k), raw_path(k)):
        if os.path.exists(p):
            os.remove(p)


# ----------------------------------------------------------------------------- one long take per video
#
# A whole video (or a stretch of it) read in one take is cut into the same per-line files a line-by-line take
# makes. Two ways to find the lines:
#   taps:   the recorder notes when the reader pressed -> (next line) or <- (reread a line); each tap is moved to the
#           nearest pause, and a line read twice keeps the last reading.
#   pauses: with no taps (an uploaded file, or they just read), the cuts go in the pauses that best fit the script:
#           exactly one cut between each pair of lines, preferring long pauses, with each piece about as long as
#           its line's share of the words.
# Every piece much shorter or longer than its line's share is flagged for a listen.

FRAME = 0.01            # seconds per energy frame
MIN_PAUSE = 0.2         # shorter gaps are part of a sentence


def _decode(path: str) -> np.ndarray:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", path, "-af", "highpass=f=70",
                        "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or "ffmpeg could not read the recording")
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _limit(x: np.ndarray, gain_db: float) -> np.ndarray:
    """Turn the take up by gain_db, with ffmpeg's limiter keeping peaks under -1 dBFS (no added delay)."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
                        "-i", "-", "-af", f"volume={gain_db:.2f}dB,alimiter=limit=0.891:attack=5:release=60:level=0:latency=1",
                        "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or "ffmpeg limiter failed")
    y = np.frombuffer(r.stdout, dtype=np.float32)
    return np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]


def recut(n: int, spoken_lines: list, moves: dict | None = None) -> dict:
    """Cut video n's last long take again from the saved recording (after a change to the cutting).

    moves: {line: seconds} puts the end of that line at the pause nearest `seconds` into the take; every other
    break stays where the last cut put it."""
    try:
        with open(os.path.join(DIR, f"long-{n}.json"), encoding="utf-8") as f:
            info = json.load(f)
    except FileNotFoundError:                 # the last cut failed: start from the newest recording of the video
        takes = sorted((p for p in os.listdir(RAW) if p.startswith(f"video-{n}-from-")),
                       key=lambda p: os.path.getmtime(os.path.join(RAW, p)))
        if not takes:
            raise
        info = {"raw": takes[-1], "marks": None, "lines": [], "take_seconds": 0}
    raw = os.path.join(RAW, info["raw"])
    first = int(re.search(r"from-(\d+)", info["raw"]).group(1))
    marks = info.get("marks") or {}
    if moves:
        done = info["lines"]
        events = [[float(moves.get(a["line"], (a["end"] + b["start"]) / 2)), b["line"]] for a, b in zip(done, done[1:])]
        marks = {"events": events, "stop": marks.get("stop", info["take_seconds"]), "moved": moves}
    with open(raw, "rb") as f:
        data = f.read()
    return save_long_take(n, data, spoken_lines, first, marks, raw.rsplit(".", 1)[1])


def _energy(x: np.ndarray):
    """Per-10 ms level in dB, the same with clicks (anything under 70 ms) smoothed away, and the threshold
    between speech and pause."""
    from scipy.ndimage import maximum_filter1d, minimum_filter1d
    hop = int(RATE * FRAME)
    n = len(x) // hop
    db = 10 * np.log10((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-10)
    opened = maximum_filter1d(minimum_filter1d(db, 7), 7)
    floor, loud = np.percentile(opened, 10), np.percentile(opened, 95)
    thr = min(floor + 0.35 * (loud - floor), loud - 15)
    return db, opened, floor, thr


def _pauses(voiced: np.ndarray):
    """Gaps of at least MIN_PAUSE between the first and last speech, as (start_frame, end_frame)."""
    idx = np.flatnonzero(voiced)
    if not len(idx):
        return [], 0, 0
    first, last = int(idx[0]), int(idx[-1]) + 1
    out, i = [], first
    while i < last:
        if not voiced[i]:
            j = i
            while j < last and not voiced[j]:
                j += 1
            if (j - i) * FRAME >= MIN_PAUSE:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out, first, last


def syllables(text: str) -> float:
    """Rough spoken length of a line, for sharing out the take's time."""
    words = re.findall(r"[A-Za-z']+|\d+", text)
    total = 0.0
    for w in words:
        if w.isdigit():
            total += 1 + 0.8 * len(w)
        else:
            total += max(1, len(re.findall(r"[aeiouy]+", w.lower())) - (1 if w.lower().endswith("e") and len(w) > 3 else 0))
    return max(total, 1.0)


def _cuts_from_pauses(pauses, first, last, weights):
    """Choose len(weights) - 1 pauses as the line breaks (dynamic programming over the pauses)."""
    n = len(weights)
    if n == 1:
        return []
    if len(pauses) < n - 1:
        raise ValueError(f"I found {len(pauses)} pauses for {n} lines. Leave a clear pause (about a second) "
                         "after each line and try again.")
    s = np.array([p[0] for p in pauses], dtype=float) * FRAME
    e = np.array([p[1] for p in pauses], dtype=float) * FRAME
    length = e - s
    start, end = first * FRAME, last * FRAME
    speaking = (end - start) - np.sort(length)[::-1][: n - 1].sum()
    w = np.asarray(weights, dtype=float)
    # a one-word line ("Thanks!") is easy to stretch ("Thanks so much"), so no line is expected under 0.9 s
    expect = np.maximum(speaking * w / w.sum(), 0.9)
    bonus = -6.0 * np.minimum(length, 2.0)

    def seg(i, a, b):                      # cost of line i spoken from time a to time b (arrays allowed)
        d = b - a
        with np.errstate(divide="ignore", invalid="ignore"):
            c = 8.0 * np.log(d / expect[i]) ** 2
        return np.where((d > 0.35 * expect[i]) & (d < 3.0 * expect[i]), c, np.inf)

    m = len(pauses)
    dp = np.full((n - 1, m), np.inf)
    back = np.zeros((n - 1, m), dtype=int)
    dp[0] = seg(0, start, s) + bonus
    for j in range(1, n - 1):
        for p in range(j, m):
            cand = dp[j - 1, :p] + seg(j, e[:p], s[p])
            q = int(np.argmin(cand))
            dp[j, p] = cand[q] + bonus[p]
            back[j, p] = q
    final = dp[n - 2] + seg(n - 1, e, end)
    p = int(np.argmin(final))
    if not np.isfinite(final[p]):
        raise ValueError("I couldn't match the pauses to the script's lines. Was every line read, in order?")
    chosen = [p]
    for j in range(n - 2, 0, -1):
        p = back[j, p]
        chosen.append(p)
    return [pauses[q] for q in reversed(chosen)]


def _trim_blips(voiced: np.ndarray, a: int, b: int, short: int = 25, gap: int = 50) -> tuple:
    """Drop a short burst (under `short` frames: a key click, a bump of the desk) at either end of a piece when at
    least `gap` frames of quiet separate it from the speech, e.g. the Space press that stops the recording."""
    runs, i = [], a
    while i < b:
        if voiced[i]:
            j = i
            while j < b and voiced[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    while len(runs) > 1 and runs[0][1] - runs[0][0] < short and runs[1][0] - runs[0][1] >= gap:
        runs.pop(0)
    while len(runs) > 1 and runs[-1][1] - runs[-1][0] < short and runs[-1][0] - runs[-2][1] >= gap:
        runs.pop()
    return (runs[0][0], runs[-1][1]) if runs else (a, b)


def _snap(t: float, pauses) -> tuple:
    """The pause nearest a tap (a tap inside a pause is in it); a long pause wins a near tie."""
    f = t / FRAME
    best, score = None, None
    for p in pauses:
        dist = 0.0 if p[0] <= f <= p[1] else min(abs(f - p[0]), abs(f - p[1])) * FRAME
        sc = dist - 0.15 * min((p[1] - p[0]) * FRAME, 2.0)
        if dist <= 2.5 and (score is None or sc < score):
            best, score = p, sc
    return best or (int(f), int(f))


def _write_piece(x, db, floor, a, b, path, squeeze=()):
    """Write speech frames a..b, extended a little while the sound is still above the room, with short fades
    and a breath of silence either side. Each pause in `squeeze` (start and end frames, inside a..b) is
    shortened to SQUEEZE_TO seconds, so losing your place mid-line doesn't leave a long gap in the video."""
    hop = int(RATE * FRAME)
    lim_a, lim_b = max(0, a - 15), min(len(db), b + 25)
    while a > lim_a and db[a - 1] > floor + 6:
        a -= 1
    while b < lim_b and db[b] > floor + 6:
        b += 1
    keep = int(SQUEEZE_TO / FRAME / 2)
    parts, at = [], a
    for s, e in sorted(squeeze):
        if a < s and e < b and e - s > 2 * keep:
            parts.append(x[at * hop: (s + keep) * hop])
            at = e - keep
    parts.append(x[at * hop: b * hop])
    piece = np.concatenate(parts) if len(parts) > 1 else parts[0].copy()
    fade = int(RATE * 0.015)
    if len(piece) > 2 * fade:
        piece[:fade] *= np.linspace(0, 1, fade)
        piece[-fade:] *= np.linspace(1, 0, fade)
    piece = np.concatenate([np.zeros(int(RATE * 0.1)), piece, np.zeros(int(RATE * 0.12))])
    pcm = (np.clip(piece, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    return len(pcm) / RATE


def save_long_take(n: int, data: bytes, lines: list, first_line: int = 1, marks: dict | None = None,
                   ext: str = "webm") -> dict:
    """Cut a long take of video n into per-line takes.

    lines: the video's line texts (reworded ones included); first_line: the line the take starts on (1-based);
    marks: {"events": [[seconds, line], ...], "stop": seconds} from the recorder, where each event is a tap
    that made `line` (1-based) the current one."""
    os.makedirs(RAW, exist_ok=True)
    ext = re.sub(r"[^a-z0-9]", "", ext.lower())[:5] or "webm"
    raw = os.path.join(RAW, f"video-{n}-from-{first_line:02d}.{ext}")
    with open(raw, "wb") as f:
        f.write(data)
    x = _decode(raw)
    if len(x) < RATE:
        raise ValueError("The recording is less than a second long.")
    if np.abs(x).max() < 1e-4:
        raise ValueError(SILENT.replace("This take", "This recording"))
    db, opened, floor, thr = _energy(x)
    voiced = opened > thr
    pauses, first, last = _pauses(voiced)
    if last <= first:
        raise ValueError("I can't hear any speech in the recording. Check that the right microphone is picked.")

    # even out loudness for the whole take: speech to about -19 dBFS RMS (near -19 LUFS, usual for web video),
    # with a limiter holding the odd sharp peak under -1 dBFS instead of turning the whole take down for it
    hop = int(RATE * FRAME)
    sp = np.repeat(voiced, hop)[: len(x)]
    rms = np.sqrt(np.mean(x[: len(sp)][sp] ** 2)) if sp.any() else 0.1
    gain_db = float(np.clip(-19 - 20 * np.log10(max(rms, 1e-6)), -20, 30))
    x = _limit(x, gain_db)
    gain = 10 ** (gain_db / 20)

    events = (marks or {}).get("events") or []
    pieces = []                           # (line number, start frame, end frame)
    if events:
        mode = "taps"
        times = [0.0] + [float(t) for t, _ in events]
        current = [first_line] + [int(ln) for _, ln in events]
        bounds = [first] + [None] * len(events) + [last]
        for k, t in enumerate(times[1:], 1):
            p = _snap(t, pauses)
            bounds[k] = (p[0] + p[1]) // 2
        for k, ln in enumerate(current):
            lo, hi = bounds[k], bounds[k + 1]
            span = np.flatnonzero(voiced[lo:hi])
            if hi > lo and len(span):
                pieces.append((ln, lo + int(span[0]), lo + int(span[-1]) + 1))
        kept = {}
        for ln, a, b in pieces:           # a line read twice keeps the last reading
            kept[ln] = (a, b)
        pieces = sorted((ln, a, b) for ln, (a, b) in kept.items())
    else:
        mode = "pauses"
        wanted = list(range(first_line, len(lines) + 1))
        cuts = _cuts_from_pauses(pauses, first, last, [syllables(lines[i - 1]) for i in wanted])
        edges = [first] + [c for p in cuts for c in p] + [last]
        for k, ln in enumerate(wanted):
            a, b = edges[2 * k], edges[2 * k + 1]
            span = np.flatnonzero(voiced[a:b])
            if len(span):
                pieces.append((ln, a + int(span[0]), a + int(span[-1]) + 1))

    pieces = [(ln, *_trim_blips(voiced, a, b)) for ln, a, b in pieces]

    # flag pieces far off their share of the take
    w = {ln: syllables(lines[ln - 1]) for ln, _, _ in pieces}
    rate = sum((b - a) * FRAME for _, a, b in pieces) / max(sum(w.values()), 1)
    out = []
    for ln, a, b in pieces:
        k = key(n, ln)
        long_gaps = [(s, e) for s, e in pauses if a < s and e < b and (e - s) * FRAME > SQUEEZE_OVER]
        secs = _write_piece(x, db + 20 * np.log10(gain), floor + 20 * np.log10(gain), a, b, wav_path(k), long_gaps)
        ratio = (b - a) * FRAME / (w[ln] * rate)
        flag = ("much shorter than the line usually takes; check that it holds the whole line" if ratio < 0.55
                else "much longer than the line usually takes; check that it doesn't run into the next line"
                if ratio > 1.8 else "")
        out.append({"key": k, "line": ln, "start": round(a * FRAME, 2), "end": round(b * FRAME, 2),
                    "seconds": round(secs, 2), "flag": flag,
                    "shortened": [[round(s * FRAME, 2), round(e * FRAME, 2)] for s, e in long_gaps]})
    covered = {ln for ln, _, _ in pieces}
    expected = ({int(ln) for _, ln in events} | {first_line}) if events else set(range(first_line, len(lines) + 1))
    result = {"mode": mode, "take_seconds": round(len(x) / RATE, 1), "lines": out,
              "missing": [key(n, ln) for ln in sorted(expected - covered)]}
    with open(os.path.join(DIR, f"long-{n}.json"), "w", encoding="utf-8") as f:
        json.dump(dict(result, raw=os.path.basename(raw), marks=marks), f, indent=1)
    return result
