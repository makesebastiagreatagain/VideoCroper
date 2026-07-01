# Bug Audit Report

This report summarizes the critical technical issues identified in the **ViralClips** application workspace, along with the plan to resolve them.

---

## Critical Issues & Root Causes

### 1. Subtitle Download Failure Stalls (HTTP 429) [NEW]
- **Problem:** YouTube sometimes rate-limits subtitle endpoints, throwing an `HTTP Error 429: Too Many Requests` when trying to download `en` subtitles. Since subtitle flags were bundled into the core `yt-dlp` download flags, a subtitle download failure crashed the entire video download process.
- **Impact:** The pipeline would fail completely even if the video itself could have been downloaded successfully.
- **Fix:** Split subtitle flags and wrap the download process in a fallback loop. If the primary download (with subtitles) fails, retry downloading the video format *without* subtitles.

### 2. Docker Build Failures (Deployment Block)
- **Problem:** `frontend/Dockerfile` uses Next.js standalone output:
  ```dockerfile
  COPY --from=builder /app/.next/standalone ./
  ```
  However, `frontend/next.config.js` does not have `output: 'standalone'` enabled.
- **Impact:** `docker compose up --build` fails immediately with a "directory not found" error during the copy phase.
- **Fix:** Add `output: 'standalone'` to `frontend/next.config.js`.

### 3. ESLint Configuration Missing
- **Problem:** Running `npm run lint` or `next lint` fails because there is no ESLint configuration file in the `frontend` folder, causing it to block on interactive terminal input.
- **Impact:** CI/CD builds or command-line lint checks fail.
- **Fix:** Create a `.eslintrc.json` file extending `next/core-web-vitals`.

### 4. SSE Job Progress & Error Update Bug (Critical Runtime Error)
- **Problem:** The Server-Sent Events (SSE) update loop in `backend/main.py` uses `state.progress != last_progress` to decide whether to push updates to the browser.
- **Impact:** If a download or validation error occurs at the very start of a job when `progress` is still `0`, the status changes to `JobStatus.ERROR` but since `progress` remains `0`, the event is never yielded. The client connection closes without receiving the error details, causing the UI to hang forever in the "Queued..." state.
- **Fix:** Track full state differences (e.g. serialize the dict state and compare it) rather than just `progress` changes.

### 5. Broken Video Previews (Local & Container Port Mismatch)
- **Problem:** In `frontend/components/ClipGrid.tsx`, `videoUrl` uses a relative path (`/outputs/...`), assuming Next.js dev server proxying works.
- **Impact:** While local dev works (due to rewrites proxying to `localhost:8000`), in Docker, Next.js tries to proxy to `localhost:8000` which refers to localhost inside the *frontend* container rather than the *backend* container. This breaks video playback with a Connection Refused error.
- **Fix:** Use the absolute URL (`process.env.NEXT_PUBLIC_API_URL` prefixed URL) for both playback and download.

### 6. Heatmap and Transcript Fallback Inefficiency (Segment Selection Bug)
- **Problem:** In `backend/services/engagement.py`, `_non_overlapping` discards all valid segments and completely resets them to evenly-spaced fallbacks if fewer than 5 segments are found.
- **Impact:** If 3 or 4 high-quality segments are found using the YouTube heatmap or TF-IDF, they are thrown away entirely.
- **Fix:** Pad the existing chosen segments with additional non-overlapping segments from the evenly-spaced fallback until we have exactly 5.

---

## Action Plan
1. Configure ESLint and standalone build outputs in the frontend.
2. Direct-rewrite API path handling in `frontend/components/ClipGrid.tsx`.
3. Fix the state-change tracking logic in the backend's SSE handler.
4. Improve fallback segment selection in `backend/services/engagement.py`.
5. Implement subtitle download fallback to handle HTTP 429 errors gracefully.
6. Run lint, builds, and backend checks to verify.
