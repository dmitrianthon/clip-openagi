#!/usr/bin/env python3
"""Draw docs/workflow.svg. Needs Lucide icons: python3 scripts/diagram.py path/to/lucide-static/icons"""
import html
import re
import sys
from pathlib import Path

ICONS = Path(sys.argv[1])
W, H = 2016, 1500
X0, PITCH, BW, BH = 125, 313, 248, 94
INK, GREY = "#111", "#d9d9d9"
o = []


def cx(c):
    return X0 + c * PITCH + BW / 2


def text(x, y, s, size=15, weight=400, fill="#444", anchor="start", family=""):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{family}>{html.escape(s)}</text>')


def icon(name, x, y, color, size=22):
    body = re.search(r"<svg[^>]*>(.*)</svg>", (ICONS / f"{name}.svg").read_text(), re.S)[1]
    o.append(f'<g transform="translate({x} {y}) scale({size / 24})" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</g>')


def box(c, y, kind, ic, title, a, b, tool=False):
    x = X0 + c * PITCH
    fill, ink, sub = {"you": (INK, "#fff", "#ddd"), "step": ("#fff", INK, "#444"), "file": (GREY, INK, "#333")}[kind]
    o.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="9" fill="{fill}" stroke="{INK}" stroke-width="2"/>')
    icon(ic, x + 18, y + 36, ink)
    text(x + 53, y + 33, title, 15.5, 700, ink, family=' font-family="DejaVu Sans Mono, monospace"' if kind == "file" else "")
    text(x + 53, y + 53, a, 14.5, 400, sub)
    text(x + 53, y + 72, b, 14.5, 400, sub)
    if tool:
        badge(x + BW - 5, y + 1)


def badge(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{INK}" stroke="#fff" stroke-width="3"/>')
    icon("terminal", x - 7, y - 7, "#fff", 14)


def diamond(c, y, a, b=""):
    x, m = cx(c), y + BH / 2
    o.append(f'<path d="M{x - 102} {m}L{x} {m - 66}L{x + 102} {m}L{x} {m + 66}Z" fill="#fff" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>')
    if b:
        text(x, m - 4, a, 15.5, 700, INK, "middle")
        text(x, m + 16, b, 15.5, 700, INK, "middle")
    else:
        text(x, m + 6, a, 15.5, 700, INK, "middle")


def line(*pts, label=None):
    o.append(f'<path d="M{" L".join(f"{x} {y}" for x, y in pts)}" fill="none" stroke="{INK}" stroke-width="2" marker-end="url(#a)"/>')
    if label:
        text(label[1], label[2], label[0], 15, 700, INK, "middle")


def right(c, y, frm="box", to="box", label=None):
    m = y + BH / 2
    a = cx(c) + (102 if frm == "d" else BW / 2)
    b = cx(c + 1) - (102 if to == "d" else BW / 2) - 2
    line((a, m), (b, m), label=label and (label, (a + b) / 2, m - 10))


def panel(y, title):
    o.append(f'<rect x="45" y="{y}" width="1926" height="334" rx="16" fill="none" stroke="#ddd" stroke-width="2"/>')
    text(125, y + 26, title, 14, 700)


text(W / 2, 98, "Clip OpenAGI workflow", 52, 800, INK, "middle", ' letter-spacing="-1.5"')
text(W / 2, 140, "How you and your AI agent get from a quote to a video clip with a clean transcript", 21, 400, "#444", "middle")

# 1
panel(182, "1 FIND THE QUOTE")
t, b = 227, 391
box(0, t, "you", "download", "Get the repo", "Clone it once and install", "ffmpeg. No API key")
line((cx(0), t + BH), (cx(0), b - 2))
box(0, b, "you", "message-square", "Paste a quote", "Roughly how you", "remember it is fine")
right(0, b)
box(1, b, "step", "search", "Search the talks", "212 videos from the", "Open AGI channel", tool=True)
right(1, b, to="d")
diamond(2, b, "Found it?")
line((cx(2), b - 19), (cx(2), t + BH + 2), label=("No", cx(2) + 24, t + BH + 38))
box(2, t, "step", "shuffle", "Try other words", "Fewer words, or the", "speaker’s name")
line((cx(2) - BW / 2, t + BH / 2), (cx(1), t + BH / 2), (cx(1), b - 2), label=("Search again", cx(1) + 58, t + BH / 2 - 14))
right(2, b, frm="d", label="Yes")
box(3, t, "file", "database", "passages.jsonl", "The transcripts, from", "the ask-openagi repo")
line((cx(3), t + BH), (cx(3), b - 2))
box(3, b, "step", "book-open", "Read around it", "What came before", "and after", tool=True)
right(3, b)
box(4, b, "step", "user", "Name the speaker", "Only if the talk makes it", "clear. Never guess")
right(4, b)
box(5, b, "step", "text-select", "Pick the passage", "The full thought, not", "just one line")

# 2
panel(564, "2 CUT THE CLIP")
line((cx(5), b + BH), (cx(5), 540), (93, 540), (93, 773 + BH / 2), (X0 - 2, 773 + BH / 2))
t, b = 609, 773
box(0, b, "step", "download", "Get the video", "The full talk from", "YouTube, up to 1080p", tool=True)
right(0, b)
box(1, b, "step", "audio-lines", "Time every word", "Whisper listens on", "your own computer", tool=True)
right(1, b)
box(2, b, "step", "scissors", "Cut in the pauses", "ffmpeg cuts where the", "speaker takes a breath", tool=True)
right(2, b)
box(3, b, "step", "ear", "Listen back", "Transcribe the finished", "clip as a check", tool=True)
right(3, b, to="d")
diamond(4, b, "Is the whole", "quote there?")
line((cx(4), b - 19), (cx(4), t + BH + 2), label=("No", cx(4) + 24, t + BH + 38))
box(4, t, "step", "move-horizontal", "Move the cuts", "Start earlier or", "end later")
line((cx(4) - BW / 2, t + BH / 2), (cx(2), t + BH / 2), (cx(2), b - 2), label=("Cut again", cx(2) + 50, t + BH / 2 - 14))
right(4, b, frm="d", label="Yes")
box(5, b, "step", "file-video", "Keep the clip", "An MP4, plus the words", "exactly as spoken")

# 3
panel(946, "3 CLEAN THE TRANSCRIPT")
line((cx(5), b + BH), (cx(5), 922), (93, 922), (93, 1155 + BH / 2), (X0 - 2, 1155 + BH / 2))
t, b = 991, 1155
box(0, b, "step", "eraser", "Remove the filler", "Um, uh, you know", "and false starts")
right(0, b)
box(1, b, "step", "spell-check", "Fix the grammar", "Stay close to what", "was said")
right(1, b)
box(2, b, "you", "play", "Play the clip", "Check the words and who", "said them before posting")
right(2, b, to="d")
diamond(3, b, "Happy", "with it?")
line((cx(3), b - 19), (cx(3), t + BH + 2), label=("No", cx(3) + 24, t + BH + 38))
box(3, t, "you", "message-circle", "Say what to change", "Shorter, longer or", "closer to the original")
line((cx(3) - BW / 2, t + BH / 2), (cx(0), t + BH / 2), (cx(0), b - 2), label=("Edit it again", cx(0) + 58, t + BH / 2 - 14))
right(3, b, frm="d", label="Yes")
box(4, b, "step", "badge-check", "Add the credit", "Speaker, talk, event", "and time")
right(4, b)
x = X0 + 5 * PITCH
o.append(f'<rect x="{x}" y="{t}" width="{BW}" height="{b + BH - t}" rx="26" fill="#fff" stroke="{INK}" stroke-width="3"/>')
icon("circle-check", x + 18, t + 35, INK)
text(x + 53, t + 33, "Clip and transcript", 15.5, 700, INK)
text(x + 53, t + 53, "Ready to post, with a", 14.5)
text(x + 53, t + 72, "link to the full talk", 14.5)
o.append(f'<rect x="{x + 17}" y="{t + 92}" width="{BW - 34}" height="146" rx="6" fill="#f4f4f4" stroke="#ccc"/>')
for i, (s, w) in enumerate([("Quote", 700), ("Humanoids by 2030", 400), ("Clip", 700), ("52 seconds, 1080p", 400), ("Juan Benet,", 400), ("Devcon 2024, 18:25", 400)]):
    text(x + 30, t + 116 + i * 20 + (6 if i > 1 else 0), s, 13.8, w, "#222")
line((cx(5), b + BH), (cx(5), 1304), (67, 1304), (67, 391 + BH / 2), (X0 - 2, 391 + BH / 2))
text(X0, 1330, "Next quote: start again", 15, 700, INK)

# Legend
o.append(f'<rect x="827" y="1366" width="1110" height="84" rx="9" fill="#fff" stroke="{INK}" stroke-width="2"/>')
text(850, 1414, "Legend", 19, 700, INK)
for x, w, s, fill, ink, rx, sw in [(937, 186, "You", INK, "#fff", 9, 2), (1137, 186, "Agent step", "#fff", INK, 9, 2),
                                   (1337, 186, "File it reads", GREY, INK, 9, 2), (1537, 186, "Where clips land", "#fff", INK, 20, 3)]:
    o.append(f'<rect x="{x}" y="1388" width="{w}" height="40" rx="{rx}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')
    text(x + w / 2, 1413, s, 14.5, 700, ink, "middle")
badge(1757, 1408)
text(1781, 1413, "Uses clip.py", 14.5, 700, INK)
text(X0, 1413, "clip-openagi", 15)

Path(__file__).resolve().parent.parent.joinpath("docs/workflow.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter, Helvetica, Arial, sans-serif" role="img" aria-label="Clip OpenAGI workflow">'
    f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{INK}"/></marker></defs>'
    f'<rect width="{W}" height="{H}" fill="#fff"/>{"".join(o)}</svg>\n', encoding="utf-8")
