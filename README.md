# 🎬 video-reels-ai

A local web app: paste a YouTube link and get back downloadable **30-second,
vertical (9:16) reel clips**. The app transcribes the audio locally and uses a
simple heuristic (no LLM) to pick the most engaging moments, then renders each
clip centered-cropped to a 1080×1920 vertical frame.

## TL;DR — run it

Open two terminals (keep both running), then visit **http://localhost:5173**:

```bash
# Terminal 1 — backend (API on :8000)
cd backend && poetry install && poetry run uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend (the website)
cd frontend && npm install && npm run dev
```

See [Prerequisites](#prerequisites) below if `poetry`, `ffmpeg`, or `npm` are missing.


- **Highlight selection:** heuristic — speech density + hook cues (questions,
  numbers, superlatives), snapped to sentence boundaries. No API keys needed.
- **Transcription:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
  running locally on CPU.
- **Clipping:** `ffmpeg` center-crop + scale to 9:16.
- **Captions:** none (clean clips).

> ⚠️ **Personal use only.** Downloading content from YouTube can conflict with
> YouTube's Terms of Service and with copyright. Use this only on videos you have
> the right to download and reuse. You are responsible for how you use it.

## Prerequisites

- **ffmpeg** on your PATH — `brew install ffmpeg`
- **Python 3.11–3.12** with [Poetry](https://python-poetry.org/) (`pip3 install poetry`)
- **Node.js 18+** and npm

> The first run downloads the Whisper `base` model (~150 MB) into a local cache.

## Run it

**1. Backend** (terminal 1):

```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload --port 8000
```

**2. Frontend** (terminal 2):

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). Paste a YouTube link,
click **Generate clips**, and watch the stages advance. When it's done, preview
each clip inline and click **Download**.

## How it works

```
POST /api/jobs  →  background thread:
   download (yt-dlp)  →  transcribe (faster-whisper)
   →  pick highlights (heuristic)  →  cut + reframe (ffmpeg)
GET  /api/jobs/{id}            → poll status + clip list
GET  /api/clips/{id}/{file}    → download an mp4
```

## Configuration

Tunables live in `backend/app/config.py`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `CLIP_LEN` | `30` | Clip length in seconds |
| `MAX_CLIPS` | `5` | Max clips per video |
| `MAX_SOURCE_SECONDS` | `1200` | Reject videos longer than this |
| `WHISPER_MODEL` | `base` | faster-whisper model size (`tiny`→`medium`) |
| `OUT_WIDTH` / `OUT_HEIGHT` | `1080` / `1920` | Output frame |

## Verify a clip

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height:format=duration \
  -of default=nw=1 backend/storage/clips/<job_id>/clip_01.mp4
# expect width=1080 height=1920, duration ≈ 30
```

## Troubleshooting

- **"Could not download video: No video formats found"** — YouTube changed
  something and your `yt-dlp` is out of date. Update it:
  ```bash
  cd backend && poetry run pip install -U yt-dlp
  ```
  then restart the backend. yt-dlp needs frequent updates to keep working.

## Not included (possible future work)

AI/LLM highlight selection, burned-in captions, blurred-background reframe,
multi-user hosting, job persistence, and automatic storage cleanup.
