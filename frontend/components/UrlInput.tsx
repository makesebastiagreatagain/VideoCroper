'use client'

import { useState, useRef, useCallback } from 'react'
import { Sparkles, Link2, AlertCircle, Loader2 } from 'lucide-react'
import clsx from 'clsx'

interface UrlInputProps {
  onSubmit: (url: string) => void
  isLoading: boolean
}

const YOUTUBE_RE =
  /^(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:watch\?v=|shorts\/|embed\/)|youtu\.be\/)[\w-]{11}/

export default function UrlInput({ onSubmit, isLoading }: UrlInputProps) {
  const [url, setUrl]       = useState('')
  const [error, setError]   = useState('')
  const [focused, setFocused] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const validate = useCallback((val: string) => {
    if (!val.trim()) return 'Please enter a YouTube URL.'
    if (!YOUTUBE_RE.test(val.trim())) return 'Please enter a valid YouTube video URL.'
    return ''
  }, [])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const err = validate(url)
    if (err) { setError(err); inputRef.current?.focus(); return }
    setError('')
    onSubmit(url.trim())
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setUrl(e.target.value)
    if (error) setError('')
  }

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData('text')
    const trimmed = pasted.trim()
    // Auto-submit if pasted value looks like a YT URL
    if (YOUTUBE_RE.test(trimmed)) {
      e.preventDefault()
      setUrl(trimmed)
      setError('')
      setTimeout(() => onSubmit(trimmed), 80)
    }
  }

  return (
    <form onSubmit={handleSubmit} id="url-form" aria-label="YouTube URL input form">
      {/* Input wrapper */}
      <div
        className={clsx(
          'relative flex items-center rounded-2xl transition-all duration-300',
          'border bg-surface-card',
          focused && !error
            ? 'border-brand-500 shadow-[0_0_0_3px_rgba(217,70,239,0.18)]'
            : error
            ? 'border-red-500/60 shadow-[0_0_0_3px_rgba(239,68,68,0.12)]'
            : 'border-surface-border hover:border-brand-600/50',
        )}
      >
        {/* Left icon */}
        <div className="flex items-center justify-center pl-5 pr-2 text-slate-400">
          <Link2 size={20} aria-hidden="true" />
        </div>

        {/* Input */}
        <input
          ref={inputRef}
          id="youtube-url-input"
          type="url"
          value={url}
          onChange={handleChange}
          onPaste={handlePaste}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder="Paste your YouTube URL here…"
          aria-label="YouTube video URL"
          aria-describedby={error ? 'url-error' : undefined}
          aria-invalid={!!error}
          autoComplete="off"
          spellCheck={false}
          disabled={isLoading}
          className={clsx(
            'flex-1 bg-transparent py-5 pr-4 text-base text-white placeholder-slate-500',
            'focus:outline-none disabled:cursor-not-allowed disabled:opacity-60',
          )}
        />

        {/* Submit button */}
        <div className="pr-3">
          <button
            id="generate-clips-btn"
            type="submit"
            disabled={isLoading}
            className={clsx(
              'btn-brand flex items-center gap-2.5 py-3.5 disabled:cursor-not-allowed disabled:opacity-60',
              isLoading && 'cursor-not-allowed opacity-70',
            )}
            aria-label="Generate viral clips"
          >
            {isLoading ? (
              <Loader2 size={18} className="animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles size={18} aria-hidden="true" />
            )}
            <span className="hidden sm:inline">
              {isLoading ? 'Processing…' : 'Generate Clips'}
            </span>
          </button>
        </div>
      </div>

      {/* Error message */}
      {error && (
        <p
          id="url-error"
          role="alert"
          className="mt-2.5 flex items-center gap-2 text-sm text-red-400"
        >
          <AlertCircle size={15} aria-hidden="true" />
          {error}
        </p>
      )}

      {/* Hint */}
      {!error && (
        <p className="mt-2.5 text-center text-xs text-slate-500">
          Supports any public YouTube video · Clips are 15–60 seconds · Output: 1080×1920 9:16
        </p>
      )}
    </form>
  )
}
