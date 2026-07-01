'use client'

import { useRef, useState } from 'react'
import { Download, Play, Pause, Clock, TrendingUp, Info } from 'lucide-react'
import clsx from 'clsx'
import type { ClipResult } from '@/lib/api'

interface ClipGridProps {
  clips:  ClipResult[]
  jobId:  string
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

function formatDuration(seconds: number): string {
  return `${Math.round(seconds)}s`
}

interface ClipCardProps {
  clip:   ClipResult
  jobId:  string
  index:  number
}

function ClipCard({ clip, jobId, index }: ClipCardProps) {
  const videoRef  = useRef<HTMLVideoElement>(null)
  const [playing, setPlaying] = useState(false)
  const [loaded,  setLoaded]  = useState(false)

  const apiBaseUrl  = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'
  const videoUrl    = `${apiBaseUrl}/outputs/${jobId}/clip_${clip.index}.mp4`
  const downloadUrl = `${apiBaseUrl}${clip.url}`

  const togglePlay = () => {
    if (!videoRef.current) return
    if (playing) {
      videoRef.current.pause()
    } else {
      videoRef.current.play()
    }
  }

  const scorePercent = Math.round(clip.score * 100)
  const scoreColor =
    scorePercent >= 70 ? 'text-emerald-400' :
    scorePercent >= 40 ? 'text-yellow-400'  : 'text-blue-400'

  return (
    <article
      id={`clip-card-${clip.index}`}
      className={clsx(
        'glass rounded-2xl overflow-hidden group transition-all duration-500',
        'hover:border-brand-500/40 hover:shadow-[0_0_24px_rgba(217,70,239,0.15)]',
        'animate-slide-up opacity-0',
      )}
      style={{ animationDelay: `${index * 80}ms`, animationFillMode: 'forwards' }}
      aria-label={`Clip ${clip.index} — ${formatTime(clip.start)} to ${formatTime(clip.end)}`}
    >
      {/* ── Video player ── */}
      <div className="relative aspect-[9/16] bg-black overflow-hidden">
        {/* Clip number badge */}
        <div
          aria-hidden="true"
          className="absolute top-3 left-3 z-20 flex items-center gap-1.5 rounded-full bg-black/60 px-3 py-1 text-xs font-bold text-white backdrop-blur-sm"
        >
          <span className="gradient-text">#{clip.index}</span>
        </div>

        {/* Score badge */}
        {clip.score > 0 && (
          <div
            aria-label={`Engagement score: ${scorePercent}%`}
            className="absolute top-3 right-3 z-20 flex items-center gap-1 rounded-full bg-black/60 px-2.5 py-1 text-xs font-semibold backdrop-blur-sm"
          >
            <TrendingUp size={11} aria-hidden="true" className={scoreColor} />
            <span className={scoreColor}>{scorePercent}%</span>
          </div>
        )}

        {/* Loading skeleton */}
        {!loaded && (
          <div className="absolute inset-0 shimmer" aria-hidden="true" />
        )}

        {/* Video element */}
        <video
          ref={videoRef}
          src={videoUrl}
          className={clsx('h-full w-full object-cover', !loaded && 'opacity-0')}
          playsInline
          loop
          preload="metadata"
          aria-label={`Clip ${clip.index} preview`}
          onLoadedMetadata={() => setLoaded(true)}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => setPlaying(false)}
        />

        {/* Play/pause overlay */}
        <button
          id={`clip-${clip.index}-play-btn`}
          onClick={togglePlay}
          aria-label={playing ? `Pause clip ${clip.index}` : `Play clip ${clip.index}`}
          className={clsx(
            'absolute inset-0 flex items-center justify-center z-10',
            'transition-opacity duration-300',
            playing ? 'opacity-0 group-hover:opacity-100' : 'opacity-100',
          )}
        >
          <div className="relative flex h-14 w-14 items-center justify-center rounded-full bg-black/50 backdrop-blur-sm border border-white/20 transition-transform duration-200 hover:scale-110">
            {/* Pulse ring */}
            {!playing && (
              <span className="absolute inset-0 rounded-full bg-brand-500/30 animate-ping" aria-hidden="true" />
            )}
            {playing ? (
              <Pause size={22} className="text-white" aria-hidden="true" />
            ) : (
              <Play size={22} className="text-white translate-x-0.5" aria-hidden="true" />
            )}
          </div>
        </button>
      </div>

      {/* ── Meta info ── */}
      <div className="p-4 space-y-3">
        {/* Time range & duration */}
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-1.5 text-slate-300 font-medium">
            <Clock size={13} className="text-slate-500" aria-hidden="true" />
            <span>{formatTime(clip.start)} – {formatTime(clip.end)}</span>
          </div>
          <span className="rounded-md bg-surface-hover px-2 py-0.5 text-xs font-mono text-slate-400">
            {formatDuration(clip.duration)}
          </span>
        </div>

        {/* Reason tooltip */}
        {clip.reason && (
          <div
            className="flex items-start gap-2 rounded-lg bg-surface-hover/60 px-3 py-2"
            title={clip.reason}
          >
            <Info size={12} className="mt-0.5 flex-shrink-0 text-brand-400" aria-hidden="true" />
            <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
              {clip.reason}
            </p>
          </div>
        )}

        {/* Download button */}
        <a
          id={`clip-${clip.index}-download-btn`}
          href={downloadUrl}
          download={`viral_clip_${clip.index}.mp4`}
          className="btn-download w-full justify-center"
          aria-label={`Download clip ${clip.index} as MP4`}
        >
          <Download size={14} aria-hidden="true" />
          Download Clip {clip.index}
        </a>
      </div>
    </article>
  )
}

export default function ClipGrid({ clips, jobId }: ClipGridProps) {
  if (clips.length === 0) return null

  return (
    <section id="clips-grid-section" aria-label="Generated viral clips" className="mt-10">
      {/* Section header */}
      <div className="mb-6 text-center animate-slide-up opacity-0" style={{ animationFillMode: 'forwards' }}>
        <h2 className="text-2xl font-bold text-white">
          🎬 Your{' '}
          <span className="gradient-text">5 Viral Clips</span>{' '}
          are ready!
        </h2>
        <p className="mt-2 text-sm text-slate-400">
          All clips are 1080×1920 (9:16) · Perfect for TikTok, Reels & Shorts
        </p>
      </div>

      {/* Responsive grid: 1 col → 3 col → 5 col */}
      <div
        className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 stagger-children"
        role="list"
        aria-label="Clip cards"
      >
        {clips.map((clip, i) => (
          <div key={clip.index} role="listitem">
            <ClipCard clip={clip} jobId={jobId} index={i} />
          </div>
        ))}
      </div>

      {/* Download all hint */}
      <p className="mt-6 text-center text-xs text-slate-600">
        Right-click any video → Save Video As… or use the download buttons above
      </p>
    </section>
  )
}
