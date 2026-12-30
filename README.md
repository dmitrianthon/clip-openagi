# Clip OpenAGI

Give it a quote. Get the video clip where someone said it, and a clean transcript to post with it.

It covers the 212 videos on the [Open AGI YouTube channel](https://www.youtube.com/@openagixyz), using the transcripts from [ask-openagi](https://github.com/dmitrianthon/ask-openagi). For any other YouTube video, bring the link and the time.

## How it works

![Workflow: find the quote, cut the clip, clean the transcript](docs/workflow.png)

## Example

**Quote:** "thousands to millions of humanoids by 2030"

**Clip:** 52 seconds from [Building Trust in AI](https://www.youtube.com/watch?v=BO31YoJyZS0&t=1105s), Devcon 2024, starting at 18:25. Speaker: Juan Benet.

| As spoken | Cleaned |
|---|---|
| Like by 2030 we'll probably have thousands to millions of humanoids, um, if we can grab on to, you know, like a good enough problem that they can solve. | By 2030, we'll probably have thousands to millions of humanoids, if we can grab on to a good enough problem that they can solve. |

## Set it up

You need Python 3.10 or newer, git and [ffmpeg](https://ffmpeg.org/download.html) (on a Mac: `brew install ffmpeg`). There is no API key.

```bash
git clone https://github.com/dmitrianthon/clip-openagi
cd clip-openagi
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The first search downloads the transcripts, and the first clip downloads the Whisper speech model (about 500 MB). Whisper runs on your own computer.

## Use it with an AI agent

Open this folder in Claude Code, Cursor or Codex and paste a quote:

> Clip this: "by 2030 we'll probably have thousands to millions of humanoids"

The agent finds the talk, cuts the clip and cleans the transcript. Its instructions are in [SKILL.md](.claude/skills/clip-openagi/SKILL.md) and [AGENTS.md](AGENTS.md).

## Use it from the terminal

```bash
# 1. Find the talk, then read around the match
.venv/bin/python clip.py find "thousands to millions of humanoids by 2030"
.venv/bin/python clip.py read BO31YoJyZS0:50

# 2. Get the exact time of every word, and the pauses
.venv/bin/python clip.py listen BO31YoJyZS0 18:25 19:17

# 3. Cut the clip and check that the quote is in it
.venv/bin/python clip.py cut BO31YoJyZS0 18:25.75 19:17.75 --name humanoids-by-2030 --quote "thousands to millions of humanoids"
```

You get `clips/humanoids-by-2030.mp4` and `clips/humanoids-by-2030.raw.txt`, the words as spoken. The cleaned transcript is the one step the tool leaves to you or your agent.

Full videos are kept in `source/` so the next clip from the same talk is faster. They can be a few hundred MB each and are safe to delete. Neither folder is uploaded to GitHub.

## Before you post

Play the clip. Whisper can mishear words, and many panels don't say who is speaking. The videos belong to their owners, so check that you may reuse them.

## If something fails

- **A download fails with "403 Forbidden":** YouTube changes often. Run `.venv/bin/pip install -U -r requirements.txt` and try again.
- **The quote isn't found:** use fewer, more unusual words. Search matches words, not meaning.
- **`CHECK: not heard in the clip`:** the cut may be too tight, or Whisper misheard a word. Compare with `listen`.

## Change the diagram

`python3 scripts/diagram.py path/to/lucide-static/icons` draws `docs/workflow.svg`. Icons are from [Lucide](https://lucide.dev). `docs/workflow.png` is a screenshot of it with the Inter font.
