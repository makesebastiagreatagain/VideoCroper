# ViralClips 🎬

> Turn any YouTube video into **5 viral vertical clips** (9:16 · TikTok / Reels / Shorts) in minutes using AI-powered engagement detection.

![Tech Stack](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi) ![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=next.js) ![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)

---

## ✨ Features

| Feature | Detail |
|---|---|
| 🧠 **Engagement AI** | YouTube heatmap → TF-IDF transcript analysis → evenly-spaced fallback |
| ✂️ **Smart 9:16 Crop** | Face-detection centring via OpenCV, or blur-pad for portrait sources |
| ⚡ **Real-time Progress** | Server-Sent Events (SSE) push updates — no polling |
| 📲 **5 Clips** | Each 15–60 s, 1080×1920, H.264/AAC |
| 🔒 **No Auth** | Paste a URL, get clips — zero sign-up |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+ with pip
- Node.js 18+ with npm
- **FFmpeg** installed and on `$PATH` (`brew install ffmpeg` on macOS)

### 1. Backend

```bash
# From the project root:
bash start_backend.sh
# → FastAPI on http://localhost:8000
# → Swagger docs at http://localhost:8000/docs
```

### 2. Frontend (new terminal)

```bash
bash start_frontend.sh
# → Next.js on http://localhost:3000
```

Open **http://localhost:3000**, paste a YouTube URL, click **Generate Clips**.

---

## 🏗 Architecture

```
/
├── backend/
│   ├── main.py                 # FastAPI app + SSE streaming
│   ├── models.py               # Pydantic schemas (JobState, ClipResult)
│   ├── services/
│   │   ├── downloader.py       # yt-dlp wrapper (metadata + stream download)
│   │   ├── engagement.py       # Heatmap / TF-IDF / evenly-spaced segment finder
│   │   └── cropper.py          # FFmpeg 9:16 vertical crop + OpenCV subject detection
│   ├── outputs/                # Generated MP4 clips (served as static files)
│   └── requirements.txt
└── frontend/
    ├── app/
    │   ├── layout.tsx           # Root layout (Inter font, dark bg, SEO metadata)
    │   └── page.tsx             # Main page (hero, URL input, progress, clip grid)
    ├── components/
    │   ├── UrlInput.tsx         # Validated URL input with auto-paste detection
    │   ├── ProgressTracker.tsx  # Step indicator + progress bar (SSE-driven)
    │   └── ClipGrid.tsx         # 5 vertical video cards with download buttons
    └── lib/
        └── api.ts               # Typed API client (startJob, getJob, subscribeToJob)
```

### Engagement Detection Priority

```
1. YouTube most-replayed heatmap  (via yt-dlp --dump-json)
      ↓ not available?
2. Transcript TF-IDF density      (via .srt subtitles)
      ↓ no subtitles?
3. Evenly-spaced fallback         (5 equal video chunks)
```

---

## 🐳 Docker

```bash
docker compose up --build
```

Backend → port 8000 · Frontend → port 3000

---

## 🧪 Backend Verification

Run without a real YouTube video:

```bash
python verify_backend.py
```

Expected output:
```
🔍  ViralClips Backend Verification
────────────────────────────────────────
✅  Importing models…
✅  Importing services…
✅  Importing FastAPI app…
✅  Testing JobState model…
✅  Testing evenly-spaced fallback…
✅  Testing heatmap strategy…
────────────────────────────────────────
🎉  All checks passed!
```

---

## ⚙️ API Reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/clips/start` | Start a job. Body: `{"url": "..."}`. Returns `{"job_id": "..."}` |
| `GET` | `/api/clips/{job_id}` | One-shot job state snapshot |
| `GET` | `/api/clips/{job_id}/stream` | SSE progress stream |
| `GET` | `/outputs/{job_id}/clip_N.mp4` | Download generated clip |
| `GET` | `/health` | Health check |

---

## 📜 Legal

ViralClips is not affiliated with YouTube. Always respect content creators' rights and YouTube's [Terms of Service](https://www.youtube.com/t/terms). Use only with content you own or have permission to process.
