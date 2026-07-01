// lib/api.ts — typed API client for the FastAPI backend

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

// ──────────────────────────── types ────────────────────────────────

export type JobStatus =
  | 'queued'
  | 'downloading'
  | 'analyzing'
  | 'cropping'
  | 'done'
  | 'error'

export interface ClipResult {
  index:    number
  start:    number
  end:      number
  duration: number
  filename: string
  url:      string
  score:    number
  reason:   string
}

export interface JobState {
  job_id:   string
  url:      string
  status:   JobStatus
  step:     string
  progress: number
  clips:    ClipResult[]
  error?:   string | null
}

// ──────────────────────────── requests ─────────────────────────────

/**
 * Start a new clip generation job.
 * Returns the job_id.
 */
export async function startJob(url: string): Promise<string> {
  const res = await fetch(`${API_BASE}/api/clips/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })

  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body?.detail ?? `HTTP ${res.status}`)
  }

  const data = await res.json()
  return data.job_id as string
}

/**
 * Fetch current job state (one-shot).
 */
export async function getJob(jobId: string): Promise<JobState> {
  const res = await fetch(`${API_BASE}/api/clips/${jobId}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

/**
 * Subscribe to SSE progress stream.
 * Calls *onUpdate* for each update; resolves/rejects when done or error.
 */
export function subscribeToJob(
  jobId:    string,
  onUpdate: (state: JobState) => void,
): () => void {
  const es = new EventSource(`${API_BASE}/api/clips/${jobId}/stream`)

  es.onmessage = (e) => {
    try {
      const state: JobState = JSON.parse(e.data)
      onUpdate(state)
      if (state.status === 'done' || state.status === 'error') {
        es.close()
      }
    } catch {
      // ignore parse errors
    }
  }

  es.onerror = () => {
    es.close()
  }

  // Return a cleanup function
  return () => es.close()
}
