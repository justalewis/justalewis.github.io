"""Build the walkthrough videos from the recorded takes and the page screenshots.

    python make_videos.py --check        # which videos have all their takes
    python make_videos.py 3              # build video 3 (Course tour)
    python make_videos.py index rsi      # or by name: the part after "walkthrough-"
    python make_videos.py                # build every video whose takes are all recorded

For each video it writes, into ../../online-teaching/media/ (or NARRATE_OUT):
    walkthrough-<slug>.mp4            each line's recorded take over that line's screenshot (no text burned in)
    walkthrough-<slug>.vtt            soft captions, one cue per line (reworded text if you reworded it)
    walkthrough-<slug>.transcript.txt the spoken text, one paragraph per line

A video with any line not recorded is refused, with the missing lines listed, and nothing is written for it.
Pictures come from shots/ (python screens.py takes them); any that are missing are taken first.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import wave

import narration
import scripts as sc
import screens

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("NARRATE_OUT") or os.path.abspath(os.path.join(HERE, "..", "..", "online-teaching", "media"))
WORK = os.environ.get("NARRATE_WORK") or os.path.join(HERE, "work")
GAP = 0.35          # quiet after each line, seconds
LEAD = 0.3          # quiet before the first line


def stamp(s: float) -> str:
    ms = round(s * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def texts(n: int) -> list:
    """Each line's spoken text: the script's, or the one reworded in the recorder."""
    edits = narration.load_edits()
    return [edits.get(narration.key(n, x["i"]), x["text"]) for x in sc.read_scripts()[n]["lines"]]


def missing(n: int) -> list:
    return [x["i"] for x in sc.read_scripts()[n]["lines"] if not os.path.exists(narration.wav_path(narration.key(n, x["i"])))]


def out_name(n: int) -> str:
    return "walkthrough-" + sc.read_scripts()[n]["slug"]


def build(n: int) -> tuple:
    """Build video n into OUT. Raises RuntimeError (and writes nothing) if any take is missing."""
    v = sc.read_scripts()[n]
    gone = missing(n)
    if gone:
        lines = ", ".join(f"{narration.key(n, i)}" for i in gone)
        raise RuntimeError(f"video {n} ({out_name(n)}): {len(gone)} of {len(v['lines'])} lines not recorded yet: {lines}")
    keys = [narration.key(n, x["i"]) for x in v["lines"]]
    if any(not os.path.exists(screens.shot_path(k)) for k in keys):
        print(f"video {n}: taking the screenshots first...", flush=True)
        screens.make({n}, write_map=False)
    spoken = texts(n)
    work = os.path.join(WORK, str(n))
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    rate = narration.RATE
    audio, shots, cues, at = [b"\0\0" * int(rate * LEAD)], [], [], LEAD
    for x, k, text in zip(v["lines"], keys, spoken):
        with wave.open(narration.wav_path(k)) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (rate, 1, 2), f"{k}.wav: unexpected format"
            pcm = w.readframes(w.getnframes())
        pcm += b"\0\0" * int(rate * GAP)
        dur = len(pcm) / 2 / rate
        png = f"{x['i']:03d}.png"
        shutil.copyfile(screens.shot_path(k), os.path.join(work, png))
        shots.append((png, dur + (LEAD if not shots else 0)))
        audio.append(pcm)
        cues += [str(x["i"]), f"{stamp(at)} --> {stamp(at + dur - GAP)}", text, ""]
        at += dur
    with wave.open(os.path.join(work, "audio.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(audio))
    with open(os.path.join(work, "list.txt"), "w", encoding="utf-8") as f:
        for png, dur in shots:
            f.write(f"file '{png}'\nduration {dur:.3f}\n")
        f.write(f"file '{shots[-1][0]}'\n")          # ffmpeg drops the last duration without this
    mp4 = os.path.join(work, "out.mp4")
    r = subprocess.run([narration.ffmpeg(), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(work, "list.txt"),
                        "-i", os.path.join(work, "audio.wav"), "-vf", "fps=15,scale=1280:720,format=yuv420p", "-c:v", "libx264",
                        "-tune", "stillimage", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-t", f"{at:.3f}",
                        "-movflags", "+faststart", mp4], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr.strip())
    with open(os.path.join(work, "out.vtt"), "w", encoding="utf-8") as f:
        f.write("\n".join(["WEBVTT", ""] + cues))
    with open(os.path.join(work, "out.txt"), "w", encoding="utf-8") as f:
        f.write(sc.transcript(n, spoken))
    os.makedirs(OUT, exist_ok=True)
    name = out_name(n)
    shutil.move(mp4, os.path.join(OUT, name + ".mp4"))
    shutil.move(os.path.join(work, "out.vtt"), os.path.join(OUT, name + ".vtt"))
    shutil.move(os.path.join(work, "out.txt"), os.path.join(OUT, name + ".transcript.txt"))
    shutil.rmtree(work, ignore_errors=True)
    try:
        os.rmdir(WORK)
    except OSError:
        pass
    return name, at


def main(argv: list) -> int:
    scripts = sc.read_scripts()
    by_slug = {v["slug"]: n for n, v in scripts.items()}
    if "--check" in argv:
        for n, v in sorted(scripts.items()):
            gone = missing(n)
            state = "all recorded" if not gone else f"{len(v['lines']) - len(gone)}/{len(v['lines'])} recorded, missing {', '.join(str(i) for i in gone)}"
            print(f"  {n:>2}. walkthrough-{v['slug']:<22} {state}")
        return 0
    wanted = []
    for a in argv:
        if a.isdigit() and int(a) in scripts:
            wanted.append(int(a))
        elif a in by_slug or a.replace("walkthrough-", "") in by_slug:
            wanted.append(by_slug[a.replace("walkthrough-", "")])
        elif not a.startswith("--"):
            print(f"No video called {a!r}. Use a number 1-{len(scripts)} or one of: {', '.join(by_slug)}")
            return 2
    explicit = bool(wanted)
    code = 0
    for n in wanted or sorted(scripts):
        gone = missing(n)
        if gone:
            msg = f"video {n} ({out_name(n)}): not built, {len(gone)} of {len(scripts[n]['lines'])} lines not recorded yet: " \
                  + ", ".join(narration.key(n, i) for i in gone)
            print(msg)
            if explicit:
                code = 1
            continue
        name, secs = build(n)
        print(f"{name}.mp4  {int(secs // 60)}:{int(secs % 60):02d}   -> {OUT}")
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
