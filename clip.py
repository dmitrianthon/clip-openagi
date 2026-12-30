#!/usr/bin/env python3
"""Turn a quote from an Open AGI talk into a video clip.

    python clip.py find "thousands to millions of humanoids by 2030"
    python clip.py read BO31YoJyZS0:50
    python clip.py listen BO31YoJyZS0 18:25 19:17
    python clip.py cut BO31YoJyZS0 18:25.75 19:17.75 --name humanoids --quote "thousands to millions of humanoids"

Needs ffmpeg and the packages in requirements.txt.
"""
import argparse
import difflib
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / ".cache/ask-openagi"
SOURCE, CLIPS = ROOT / "source", ROOT / "clips"
ARCHIVE_URL = "https://github.com/dmitrianthon/ask-openagi"
RATE = 16000
FILLER = {"um", "uh", "erm", "hmm"}


# --- small helpers -----------------------------------------------------------

def seconds(text):
    """'18:25.75', '1:02:03' or '1105.75' as seconds."""
    if not re.fullmatch(r"(\d+:){0,2}\d+(\.\d+)?", text):
        raise argparse.ArgumentTypeError(f"{text!r} is not a time. Use 18:25.75 or 1105.75")
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def clock(t):
    t = round(t, 2)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02}:{s:05.2f}" if h else f"{m}:{s:05.2f}"


def video_id(text):
    """The 11-character ID from a YouTube link, or the ID itself."""
    if re.fullmatch(r"[\w-]{11}", text):
        return text
    m = re.search(r"(?:[?&]v=|youtu\.be/|/shorts/|/live/|/embed/)([\w-]{11})(?![\w-])", text)
    if not m:
        raise argparse.ArgumentTypeError(f"{text!r} is not a YouTube link or video ID")
    return m[1]


def file_name(text):
    if not re.fullmatch(r"[\w-]+", text):
        raise argparse.ArgumentTypeError("use only letters, numbers, - and _ in the name")
    return text


def tokens(text):
    words = re.findall(r"[^\W_]+", text.lower().replace("'", "").replace("’", ""))
    return [w for w in words if w not in FILLER]


def missing(quote, heard):
    """Words of the quote that are not heard, in order, in the clip."""
    q, h = tokens(quote), tokens(heard)
    found = set()
    for block in difflib.SequenceMatcher(None, q, h, autojunk=False).get_matching_blocks():
        found.update(range(block.a, block.a + block.size))
    return [w for i, w in enumerate(q) if i not in found]


def snap(t, pauses, start, reach=0.6, air=0.12):
    """Move a cut into the nearest pause, close to the speech. Unchanged if no pause is within reach."""
    best = None
    for a, b in pauses:
        gap = max(a - t, t - b, 0)
        if gap <= reach and (best is None or gap < best[0]):
            best = (gap, a, b)
    if best is None:
        return t, False
    _, a, b = best
    if a <= t <= b:
        return t, True
    return (max(a, b - air) if start else min(b, a + air)), True


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


# --- video and audio ---------------------------------------------------------

def download(vid):
    path = SOURCE / f"{vid}.mp4"
    if not path.exists():
        SOURCE.mkdir(exist_ok=True)
        print(f"Downloading {vid}...", file=sys.stderr)
        # YouTube refuses some videos unless yt-dlp can run JavaScript, so let it find the deno in requirements.txt
        env = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"}
        run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--no-playlist",
             "-f", "bv*[vcodec^=avc1][height<=1080]+ba[ext=m4a]/b[ext=mp4]/bv*[height<=1080]+ba/b",
             "--merge-output-format", "mp4", "--remux-video", "mp4",
             "-o", SOURCE / "%(id)s.%(ext)s", f"https://www.youtube.com/watch?v={vid}"], env=env)
    return path


def audio(path, start=0.0, length=None):
    # ffmpeg decodes the sound, not faster-whisper: its own decoder breaks with newer PyAV versions
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-ss", start, "-i", path]
    if length is not None:
        cmd += ["-t", length]
    raw = run(cmd + ["-vn", "-ac", 1, "-ar", RATE, "-f", "s16le", "-"], stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def transcribe(samples, model, offset=0.0):
    """[[(time, word), ...], ...], one list per phrase."""
    from faster_whisper import WhisperModel
    # The prompt is full of filler so that Whisper keeps it: the raw transcript should show what was said.
    found, _ = WhisperModel(model, compute_type="int8").transcribe(
        samples, word_timestamps=True, initial_prompt="Um, uh, you know, like, so I think, um.")
    return [[(w.start + offset, w.word.strip()) for w in s.words] for s in found]


def find_pauses(path, start, length):
    log = run(["ffmpeg", "-hide_banner", "-ss", start, "-t", length, "-i", path, "-vn", "-af", "silencedetect=noise=-32dB:d=0.2",
               "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
    return [(start + float(e) - float(d), start + float(e))
            for e, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)]


# --- commands ----------------------------------------------------------------

def ask(args):
    if not (ARCHIVE / "ask.py").exists():
        print("Getting the transcripts (once)...", file=sys.stderr)
        run(["git", "clone", "-q", "--depth", 1, ARCHIVE_URL, ARCHIVE])
    return subprocess.run([sys.executable, str(ARCHIVE / "ask.py"), *args]).returncode


def cmd_find(a):
    args = [a.quote, "-n", str(a.n)]
    return ask(args + (["--speaker", a.speaker] if a.speaker else []) + (["--json"] if a.json else []))


def cmd_read(a):
    return ask([f"--read={a.passage}"])  # "=" because some video IDs start with "-"


def cmd_listen(a):
    path = download(a.video)
    start = max(0.0, a.start - a.pad)
    length = a.end + a.pad - start
    for phrase in transcribe(audio(path, start, length), a.model, start):
        print(" ".join(f"{word}<{clock(t)}>" for t, word in phrase))
    print("\nPauses, the best places to cut:")
    print("  ".join(f"{clock(b)}-{clock(e)}" for b, e in find_pauses(path, start, length)) or "none")
    return 0


def cmd_cut(a):
    out = CLIPS / f"{a.name}.mp4"
    if out.exists() and not a.force:
        print(f"{out} already exists. Pick another --name, or add --force to replace it.", file=sys.stderr)
        return 1
    path = download(a.video)
    start, end = a.start, a.end
    if not a.exact:
        begin = max(0.0, start - 3)
        pauses = find_pauses(path, begin, end + 3 - begin)
        start, ok1 = snap(start, pauses, True)
        end, ok2 = snap(end, pauses, False)
        for ok, name in ((ok1, "start"), (ok2, "end")):
            if not ok:
                print(f"No pause near the {name}, so it is cut exactly where you asked.", file=sys.stderr)
    CLIPS.mkdir(exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", path, "-t", f"{end - start:.3f}",
         "-c:v", "libx264", "-crf", 18, "-preset", "fast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])

    raw = "\n".join(" ".join(word for _, word in phrase) for phrase in transcribe(audio(out), a.model))
    link = f"https://www.youtube.com/watch?v={a.video}&t={int(start)}s"
    out.with_suffix(".raw.txt").write_text(f"{link}\n{clock(start)} to {clock(end)}\n\n{raw}\n", encoding="utf-8")
    print(f"{out}\n{clock(start)} to {clock(end)}, {end - start:.1f} seconds\n{link}\n\nHeard in the clip:\n{raw}")
    if a.quote:
        gone = missing(a.quote, raw)
        if gone:
            print(f"\nCHECK: not heard in the clip: {' '.join(gone)}")
            return 3
        print("\nOK: the whole quote is in the clip.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn a quote from an Open AGI talk into a video clip.")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("find", help="find which talk a quote is from")
    p.add_argument("quote")
    p.add_argument("-n", type=int, default=5, metavar="N", help="how many matches (default 5)")
    p.add_argument("--speaker", metavar="NAME", help="only talks this person took part in")
    p.add_argument("--json", action="store_true")
    p.set_defaults(run=cmd_find)

    p = sub.add_parser("read", help="read what came before and after a match")
    p.add_argument("passage", metavar="ID", help="from a find result, like BO31YoJyZS0:50")
    p.set_defaults(run=cmd_read)

    def video_args(p):
        p.add_argument("video", type=video_id, help="YouTube link or video ID")
        p.add_argument("start", type=seconds, help="like 18:25.75")
        p.add_argument("end", type=seconds)
        p.add_argument("--model", default="small", help="Whisper model (default small)")

    p = sub.add_parser("listen", help="download the video and time every word in a passage")
    video_args(p)
    p.add_argument("--pad", type=float, default=8, metavar="SECONDS", help="extra time on both sides (default 8)")
    p.set_defaults(run=cmd_listen)

    p = sub.add_parser("cut", help="cut the clip, then transcribe it to check it")
    video_args(p)
    p.add_argument("--name", type=file_name, required=True, help="file name for the clip, without .mp4")
    p.add_argument("--quote", help="check that these words are in the clip")
    p.add_argument("--exact", action="store_true", help="don't move the cuts into nearby pauses")
    p.add_argument("--force", action="store_true", help="replace a clip with the same name")
    p.set_defaults(run=cmd_cut)

    # A video ID can start with "-", which argparse would read as an option
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) > 1 and argv[0] in ("listen", "cut") and re.fullmatch(r"-[\w-]{10}", argv[1]):
        argv[1] = f"https://youtu.be/{argv[1]}"
    if len(argv) == 2 and argv[0] == "read" and argv[1].startswith("-") and ":" in argv[1]:
        argv.insert(1, "--")
    a = ap.parse_args(argv)
    if hasattr(a, "end") and a.end <= a.start:
        ap.error("the end must come after the start")
    try:
        return a.run(a)
    except subprocess.CalledProcessError as e:
        tool = "yt-dlp" if "yt_dlp" in e.cmd else Path(str(e.cmd[0])).name
        print(f"{tool} failed. {e.stderr if isinstance(e.stderr, str) else ''}".strip(), file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"Not found: {e.filename}. Is it installed?", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
