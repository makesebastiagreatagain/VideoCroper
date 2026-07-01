# ViralClips User Manual 🎬

Welcome to the **ViralClips** user manual. This document is designed to help you set up, configure, deploy, run, and understand the internal operations of ViralClips. 

ViralClips automatically transforms standard landscape (16:9) YouTube videos into **5 highly engaging vertical (9:16) clips** (optimized for TikTok, Reels, Shorts, and YouTube Shorts) using advanced AI-driven engagement analysis and face-centered subject tracking.

---

## 📖 Table of Contents
1. [🌟 Features](#-features)
2. [⚙️ Prerequisites & Installation](#️-prerequisites--installation)
3. [🚀 Quick Start Guide](#-quick-start-guide)
4. [🧠 Pipeline Internals](#-pipeline-internals)
   - [A. Engagement Peak Detection](#a-engagement-peak-detection)
   - [B. Smart 9:16 Subject-Tracking Crop](#b-smart-916-subject-tracking-crop)
5. [🐳 Running with Docker](#-running-with-docker)
6. [🔧 Configuration & Environment Variables](#-configuration--environment-variables)
7. [🏗 Architecture & Project Structure](#-architecture--project-structure)
8. [🔌 API Reference](#-api-reference)
9. [🔬 Testing & Verification](#-testing--verification)
10. [⚠️ Troubleshooting & FAQs](#️-troubleshooting--faqs)
11. [📜 License & Legal Notice](#-license--legal-notice)

---

## 🌟 Features

| Feature | Detail |
| :--- | :--- |
| **Heatmap Analysis** | Automatically leverages YouTube's "most replayed" heatmap peaks to detect organic viral moments. |
| **TF-IDF Transcript Analysis** | Falls back to natural language density scoring on transcripts when heatmaps are unavailable. |
| **Smart Subject Center** | OpenCV-based Haar Cascade face detection samples clip frames and shifts the crop window to keep creators centered. |
| **Real-time Progress (SSE)** | Direct Server-Sent Events push step-by-step processing status to the user instantly. |
| **No-Auth Simplicity** | Out-of-the-box operation with no account signups or API keys required. |

---

## ⚙️ Prerequisites & Installation

To run ViralClips locally, ensure you have the following installed on your machine:

### 1. Dependencies
- **Python 3.10+** (with `pip` and `venv`)
- **Node.js 18+** (with `npm`)
- **FFmpeg** (Must be installed and added to your system's global environment `$PATH`)
  - **macOS**: `brew install ffmpeg`
  - **Linux (Ubuntu/Debian)**: `sudo apt update && sudo apt install -y ffmpeg`
  - **Windows**: Download binaries from the [official FFmpeg site](https://ffmpeg.org/download.html) and add the `bin/` folder to your system environment variables.

---

## 🚀 Quick Start Guide

You can launch the backend and frontend simultaneously using the included startup scripts:

### Running on macOS or Linux
1. Clone your repository:
   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
   ```
2. Make scripts executable (if not already):
   ```bash
   chmod +x run.sh start_backend.sh start_frontend.sh
   ```
3. Run the master launcher script:
   ```bash
   ./run.sh
   ```
   *This automatically starts the FastAPI backend on port `8000` and the Next.js frontend on port `3000`.*

### Running on Windows
Double-click `run.bat` or execute in PowerShell:
```powershell
.\run.ps1
```

### Accessing the Web Application
- **Frontend App**: Open [http://localhost:3000](http://localhost:3000) in your browser.
- **Backend API Docs (Swagger)**: Open [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 🧠 Pipeline Internals

ViralClips processes videos in three distinct stages: **Download & Meta Extraction**, **Engagement Selection**, and **Smart 9:16 Cropping**.

```
[YouTube Link] ──> [yt-dlp Downloader] ──> [Engagement Engine] ──> [OpenCV Subject Finder] ──> [FFmpeg Crop] ──> [5 Vertical MP4s]
```

### A. Engagement Peak Detection
To extract the most interesting moments, the system runs through three fallback layers to identify 5 segments of **30 seconds each**:

1. **YouTube Heatmap Strategy (Primary)**:
   Extracts public "most replayed" viewer heatmap data using `yt-dlp`. It scans the curve and targets high-viewer engagement peaks.
2. **Transcript TF-IDF Density (First Fallback)**:
   If the heatmap is missing, the system extracts the video transcript. It scores subtitle chunks using a Term Frequency-Inverse Document Frequency (TF-IDF) algorithm to find key conversational moments.
3. **Evenly-Spaced Fallback (Second Fallback)**:
   If neither a heatmap nor subtitles are available, it divides the total video duration into 5 equal parts and targets the center point of each chunk.

*Overlap Prevention:* In all strategies, the engine sorts candidates by score descending and ensures no two clips overlap, selecting a 30-second window starting 5 seconds before the engagement peak.

### B. Smart 9:16 Subject-Tracking Crop
Standard centering crops out the speaker if they are sitting on either side of the 16:9 frame. ViralClips solves this using **Smart OpenCV Centering**:
1. It reads the segment to crop and extracts 5 sampled frames evenly across the 30-second duration.
2. It processes each frame with an OpenCV **Haar Cascade classifier** to find human faces.
3. It averages the detected horizontal X-coordinates.
4. It shifts the 9:16 crop box (width: `height * 9/16`) to center the dominant speaker.
5. If face detection fails, it falls back to a clean center-crop.
6. FFmpeg processes the visual crop, scales the resolution to **1080×1920**, and encodes using H.264 video (`libx264` at CRF 23) and AAC audio (`aac` at 192kbps).

---

## 🐳 Running with Docker

If you prefer containerized deployment, you do not need to install FFmpeg, Python, or Node.js locally. Simply run:

```bash
docker compose up --build
```

- **Frontend Interface**: [http://localhost:3000](http://localhost:3000)
- **Backend Server**: [http://localhost:8000](http://localhost:8000)

Docker mounts the backend `outputs` directory to your host file system so that generated clips persist.

---

## 🔧 Configuration & Environment Variables

Create a file named `.env` in the `backend/` folder to customize behavior (all variables are optional):

```env
# Port that Uvicorn listens on (Default is 8000)
PORT=8000

# Set to 1 to prevent deleting original landscape download files after cropping
KEEP_SOURCE=0
```

On the frontend, if your API runs on a custom port or external domain, you can configure the backend URL in `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 🏗 Architecture & Project Structure

The project has clean separation between backend (Python FastAPI) and frontend (Next.js App Router):

```
├── backend/
│   ├── main.py                  # API endpoints and Server-Sent Events (SSE) router
│   ├── models.py                # Pydantic schemas (JobState, JobStatus, ClipResult)
│   ├── requirements.txt         # Backend Python dependencies
│   ├── services/
│   │   ├── downloader.py        # yt-dlp metadata extraction & video downloader
│   │   ├── engagement.py        # Heatmap, TF-IDF, and fallback segment algorithms
│   │   └── cropper.py           # OpenCV frame sampler & FFmpeg crop execution
│   └── outputs/                 # Dynamic directory containing processed .mp4 clips
│
└── frontend/
    ├── app/
    │   ├── layout.tsx           # Application layout (Global CSS, metadata, Inter font)
    │   └── page.tsx             # Interactive dashboard (URL entry, real-time progress)
    ├── components/
    │   ├── UrlInput.tsx         # Input field with regex validation and smart auto-paste
    │   ├── ProgressTracker.tsx  # Dynamic progress bar linked to backend SSE updates
    │   └── ClipGrid.tsx         # Results panel featuring video previews and downloads
    └── lib/
        └── api.ts               # Typed client functions connecting to backend APIs
```

---

## 🔌 API Reference

| Endpoint | Method | Payload / Query | Description |
| :--- | :--- | :--- | :--- |
| `/api/clips/start` | `POST` | `{"url": "YOUTUBE_URL"}` | Initiates a clipping job and returns a unique `job_id`. |
| `/api/clips/{job_id}` | `GET` | None | Retrieves a snapshot of the current state of a job. |
| `/api/clips/{job_id}/stream`| `GET` | None | Initiates a Server-Sent Events (SSE) connection to track progress. |
| `/outputs/{job_id}/clip_N.mp4`| `GET`| None | Downloads or streams the generated vertical clip (N: 1 to 5). |
| `/health` | `GET` | None | System status check. |

---

## 🔬 Testing & Verification

Before running the full web app, you can verify that the backend's algorithms, dependencies, and imports work correctly by executing:

```bash
python verify_backend.py
```

**Expected verification output:**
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

## ⚠️ Troubleshooting & FAQs

### 1. Error: `FFmpeg not found in PATH`
Make sure FFmpeg is installed. Run `ffmpeg -version` in your terminal. If it's installed but not recognized, add it to your system's environmental variables, or restart your terminal.

### 2. OpenCV Face Detection is not shifting the crop window
OpenCV requires Python bindings (`opencv-python`) and face cascade metadata. If OpenCV is missing or runs into an error, the backend prints a warning and automatically falls back to **center-cropping**. The job will not fail.

### 3. Backend processes are slow
Processing times vary based on the original video's length and download speeds. `yt-dlp` has to retrieve video streams, and FFmpeg has to re-encode video segments. Using the Docker setup or running on a machine with multiple CPU cores speeds up re-encoding.

### 4. YouTube downloads fail (HTTP 403 / Sign-in required)
Sometimes YouTube temporarily rate-limits IP addresses. If you run into download blocks:
- Make sure `yt-dlp` is up to date:
  ```bash
  pip install --upgrade yt-dlp
  ```
- Alternatively, you can configure proxies or cookies within `backend/services/downloader.py` if your network is heavily restricted.

---

## 📜 License & Legal Notice

This application is meant for personal and creative editing purposes. ViralClips is not affiliated with YouTube or Google LLC. Make sure to adhere to YouTube's [Terms of Service](https://www.youtube.com/t/terms) and respect copyrights when using this tool.
