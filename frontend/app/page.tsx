'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import { Zap, Github, Twitter, Scissors, Activity, Shield } from 'lucide-react'
import UrlInput from '@/components/UrlInput'
import ProgressTracker from '@/components/ProgressTracker'
import ClipGrid from '@/components/ClipGrid'
import { startJob, subscribeToJob, type JobState } from '@/lib/api'

// ──────────────────── decorative blobs ────────────────────────────────

function HeroGlow() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 top-0 overflow-hidden">
      {/* Top-center radial glow */}
      <div className="absolute -top-32 left-1/2 h-[520px] w-[720px] -translate-x-1/2 rounded-full bg-brand-600/20 blur-[100px]" />
      {/* Accent blobs */}
      <div className="absolute -top-8 left-1/4 h-56 w-56 rounded-full bg-indigo-600/15 blur-[72px]" />
      <div className="absolute -top-8 right-1/4 h-56 w-56 rounded-full bg-cyan-600/10 blur-[72px]" />
    </div>
  )
}

// ──────────────────── feature pills ───────────────────────────────────

const FEATURES = [
  { icon: <Activity size={14} />, label: 'AI Engagement Detection' },
  { icon: <Scissors size={14} />, label: 'Smart 9:16 Crop' },
  { icon: <Zap size={14} />, label: '5 Clips Generated' },
  { icon: <Shield size={14} />, label: 'No Account Required' },
]

// ──────────────────── stat counter ────────────────────────────────────

function StatPill({ value, label }: { value: string; label: string }) {
  return (
    <div className="flex flex-col items-center gap-0.5">
      <span className="text-2xl font-extrabold gradient-text">{value}</span>
      <span className="text-xs text-slate-500 uppercase tracking-widest">{label}</span>
    </div>
  )
}

// ──────────────────── main page ────────────────────────────────────────

export default function HomePage() {
  const [jobState, setJobState]   = useState<JobState | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const cleanupRef = useRef<(() => void) | null>(null)

  // Clean up SSE on unmount
  useEffect(() => () => cleanupRef.current?.(), [])

  const handleSubmit = useCallback(async (url: string) => {
    // Cancel any previous SSE
    cleanupRef.current?.()
    cleanupRef.current = null

    setIsLoading(true)
    setJobState(null)

    try {
      const jobId = await startJob(url)

      // Seed initial state
      setJobState({
        job_id:   jobId,
        url,
        status:   'queued',
        step:     'Queued…',
        progress: 0,
        clips:    [],
      })

      // Subscribe to SSE updates
      const unsub = subscribeToJob(jobId, (state) => {
        setJobState(state)
        if (state.status === 'done' || state.status === 'error') {
          setIsLoading(false)
        }
      })
      cleanupRef.current = unsub
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err)
      setJobState({
        job_id:   'error',
        url,
        status:   'error',
        step:     `Failed to start job: ${message}`,
        progress: 0,
        clips:    [],
        error:    message,
      })
      setIsLoading(false)
    }
  }, [])

  const isDone  = jobState?.status === 'done'
  const isError = jobState?.status === 'error'
  const showProgress = !!jobState && !isDone

  return (
    <main className="relative min-h-screen overflow-x-hidden">
      <HeroGlow />

      {/* ── Nav ── */}
      <nav className="relative z-10 flex items-center justify-between px-6 py-5 sm:px-10" aria-label="Main navigation">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-indigo-500">
            <Zap size={16} className="text-white" aria-hidden="true" />
          </div>
          <span className="text-lg font-bold tracking-tight text-white">
            Viral<span className="gradient-text">Clips</span>
          </span>
        </div>

        <div className="flex items-center gap-3">
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="View source on GitHub"
            className="flex items-center gap-1.5 rounded-lg border border-surface-border px-3 py-1.5 text-sm text-slate-400 transition-colors hover:border-slate-500 hover:text-white"
          >
            <Github size={15} aria-hidden="true" />
            <span className="hidden sm:inline">Source</span>
          </a>
        </div>
      </nav>

      {/* ── Hero ── */}
      <section
        id="hero"
        className="relative z-10 mx-auto max-w-4xl px-6 pb-10 pt-16 text-center sm:px-10"
        aria-label="Hero section"
      >
        {/* Badge */}
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-brand-500/30 bg-brand-500/10 px-4 py-1.5 text-sm font-medium text-brand-300">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand-400 opacity-75" aria-hidden="true" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-brand-500" aria-hidden="true" />
          </span>
          AI-Powered · No Login Required · Free
        </div>

        {/* Headline */}
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
          Turn Any YouTube Video Into{' '}
          <br className="hidden sm:block" />
          <span className="gradient-text">5 Viral Shorts</span>
        </h1>

        {/* Subheadline */}
        <p className="mx-auto mt-5 max-w-xl text-base text-slate-400 sm:text-lg">
          Paste a YouTube link. Our AI detects the most engaging moments using heatmap
          data, crops them to perfect 9:16 vertical video, and delivers 5 ready-to-post clips.
        </p>

        {/* Feature pills */}
        <div className="mt-6 flex flex-wrap items-center justify-center gap-2" aria-label="Key features">
          {FEATURES.map((f) => (
            <span
              key={f.label}
              className="flex items-center gap-1.5 rounded-full border border-surface-border bg-surface-card px-3 py-1 text-xs font-medium text-slate-400"
            >
              <span className="text-brand-400" aria-hidden="true">{f.icon}</span>
              {f.label}
            </span>
          ))}
        </div>

        {/* Stats row */}
        <div
          className="mx-auto mt-10 flex max-w-sm items-center justify-around rounded-2xl border border-surface-border bg-surface-card/50 py-5"
          aria-label="App statistics"
        >
          <StatPill value="9:16"  label="Aspect Ratio" />
          <div aria-hidden="true" className="h-8 w-px bg-surface-border" />
          <StatPill value="5"     label="Clips" />
          <div aria-hidden="true" className="h-8 w-px bg-surface-border" />
          <StatPill value="1080p" label="Resolution" />
          <div aria-hidden="true" className="h-8 w-px bg-surface-border" />
          <StatPill value="60s"   label="Max Length" />
        </div>
      </section>

      {/* ── URL Input ── */}
      <section
        id="input-section"
        className="relative z-10 mx-auto max-w-3xl px-6 sm:px-10"
        aria-label="URL input section"
      >
        <UrlInput onSubmit={handleSubmit} isLoading={isLoading} />
      </section>

      {/* ── Progress ── */}
      {showProgress && jobState && (
        <section
          id="progress-section"
          className="relative z-10 mx-auto mt-8 max-w-3xl px-6 sm:px-10"
          aria-label="Progress section"
          aria-live="polite"
        >
          <ProgressTracker state={jobState} />
        </section>
      )}

      {/* ── Clips grid ── */}
      {isDone && jobState && jobState.clips.length > 0 && (
        <section
          id="results-section"
          className="relative z-10 mx-auto mt-4 max-w-7xl px-6 sm:px-10"
          aria-label="Results section"
          aria-live="polite"
        >
          <ClipGrid clips={jobState.clips} jobId={jobState.job_id} />
        </section>
      )}

      {/* ── How it works ── */}
      {!jobState && (
        <section
          id="how-it-works"
          className="relative z-10 mx-auto mt-20 max-w-4xl px-6 pb-20 sm:px-10"
          aria-label="How it works"
        >
          <h2 className="mb-10 text-center text-2xl font-bold text-white">
            How It <span className="gradient-text">Works</span>
          </h2>

          <div className="grid gap-5 sm:grid-cols-3 stagger-children">
            {[
              {
                step: '01',
                title: 'Paste URL',
                desc: 'Drop any public YouTube link into the input above — no login, no API keys required.',
                emoji: '🔗',
              },
              {
                step: '02',
                title: 'AI Analysis',
                desc: 'We fetch YouTube heatmap data or run transcript TF-IDF to pinpoint the 5 most engaging moments.',
                emoji: '🧠',
              },
              {
                step: '03',
                title: 'Download Clips',
                desc: '5 vertical 1080×1920 MP4s are generated with smart subject-centred cropping. Download instantly.',
                emoji: '📲',
              },
            ].map((card) => (
              <div
                key={card.step}
                className="glass animate-slide-up opacity-0 rounded-2xl p-6 transition-all duration-300 hover:border-brand-500/30 hover:shadow-[0_0_20px_rgba(217,70,239,0.1)]"
                style={{ animationFillMode: 'forwards' }}
              >
                <div className="mb-4 flex items-center gap-3">
                  <span className="text-3xl" aria-hidden="true">{card.emoji}</span>
                  <span className="font-mono text-xs font-bold text-brand-500">{card.step}</span>
                </div>
                <h3 className="mb-2 text-base font-semibold text-white">{card.title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{card.desc}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ── Footer ── */}
      <footer className="relative z-10 border-t border-surface-border py-8 text-center text-xs text-slate-600">
        <p>
          ViralClips is not affiliated with YouTube. Respect creators&apos; rights and YouTube&apos;s{' '}
          <a
            href="https://www.youtube.com/t/terms"
            target="_blank"
            rel="noopener noreferrer"
            className="underline hover:text-slate-400"
          >
            Terms of Service
          </a>
          .
        </p>
      </footer>
    </main>
  )
}
