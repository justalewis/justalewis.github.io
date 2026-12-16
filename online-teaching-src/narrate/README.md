# Narration recorder and video builder

Records Justin's voice for the ten portfolio walkthroughs and builds each into an mp4 over screenshots of the real pages. Adapted from the Canvas week-video recorder (same screen, same keys). It reads `../scripts/narration-scripts.md` and never changes it.

## Start the recorder

    cd "C:\Users\jlewis2\Documents\Claude Code Projects\The Receptaculum\online-teaching-src\narrate"
    python record_narration.py

Then open http://localhost:8025 in Chrome or Edge and allow the microphone. Ctrl+C in the terminal stops it.

If the Canvas week-video recorder is still running, it already holds port 8025 and this one will say so and quit. Close that one, or use another port: `set NARRATION_PORT=8030` (cmd) or `$env:NARRATION_PORT=8030` (PowerShell), then start it and open that port.

The pictures are already in `shots/`. The portfolio site only needs to be running (`python -m http.server 8080` from the repo root) if you change a screen or the pages change; set `PORTFOLIO_URL` if it runs on another port.

## Record

- Pick a video on the left. "Whole video in one take" shows the lines as a teleprompter: Space starts and stops; the right arrow or Enter moves to the next line (this also marks where each line ends); R rereads a line you flubbed; the left arrow goes back. If you don't tap, leave about a second of quiet between lines and the recorder finds them.
- "One line at a time": Space records and stops, P plays the take back, the arrows move between lines. A new take replaces the old one.
- Choose the microphone from the menu and watch the green bar move when you talk.
- Lines in the script that are `[in brackets]` are cues for you and are never spoken; they appear above each picture as "Cue".
- A highlighted line with a diamond (◆) is one the script author asked you to confirm. The diamond is never spoken or captioned. If a statement isn't true, reword it in the box (line-by-line mode); the caption and transcript use your reworded text. "Back to the script's wording" undoes it.

## Where files land

- Takes: `takes/` (`takes/raw/` holds the browser's original recordings, which can be large; `takes/edits.json` holds rewordings). Set `NARRATION_DIR` to keep them elsewhere. Take names are `video-line`, for example `3-04.wav`.
- Pictures: `shots/N-LL.png` (1280x720, one per spoken line). `cue-map.md` lists what each line's picture shows and which ones were guesses.
- Built videos: `..\..\online-teaching\media\walkthrough-<slug>.mp4`, `.vtt` (soft captions, no text burned into the picture) and `.transcript.txt` (spoken text, one paragraph per line). Set `NARRATE_OUT` to build somewhere else.

## Build

    python make_videos.py --check          (which videos have all their takes)
    python make_videos.py 3                (one video, by number)
    python make_videos.py rsi cv           (or by the name after "walkthrough-")
    python make_videos.py                  (every video whose takes are all recorded)

A video with a missing take is refused, with the missing lines listed, and nothing is written for it. ffmpeg is found through the `imageio_ffmpeg` package (no PATH needed).

## Override a screen

Every line's picture comes from its bracketed cues. To change one, edit `screens.json` (the `_help` entry there lists the fields). Example, show the "Awards" section of record.html for line 9-05:

    "9-05": {"page": "record.html", "heading": "Awards"}

Other fields: `selector` (CSS), `y` (pixels), `offset` (space above the target), `click` (a selector to click first), `pdf` (text to find in an embedded PDF). Then retake the pictures: `python screens.py 9` (one script) or `python screens.py` (all). `python screens.py --map` only rewrites `cue-map.md`.
