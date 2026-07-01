'use client'

import { CheckCircle2, Circle, Loader2, XCircle, Download, Zap, Activity, Scissors } from 'lucide-react'
import clsx from 'clsx'
import type { JobState } from '@/lib/api'

interface ProgressTrackerProps {
  state: JobState
}

interface Step {
  id:    string
  label: string
  icon:  React.ReactNode
  statuses: JobState['status'][]
}

const STEPS: Step[] = [
  {
    id:       'downloading',
    label:    'Downloading',
    icon:     <Download size={16} aria-hidden="true" />,
    statuses: ['downloading'],
  },
  {
    id:       'analyzing',
    label:    'Analysing Engagement',
    icon:     <Activity size={16} aria-hidden="true" />,
    statuses: ['analyzing'],
  },
  {
    id:       'cropping',
    label:    'Cropping Clips',
    icon:     <Scissors size={16} aria-hidden="true" />,
    statuses: ['cropping'],
  },
  {
    id:       'done',
    label:    'Clips Ready',
    icon:     <Zap size={16} aria-hidden="true" />,
    statuses: ['done'],
  },
]

const STATUS_ORDER: JobState['status'][] = ['queued', 'downloading', 'analyzing', 'cropping', 'done']

function getStepState(step: Step, currentStatus: JobState['status']): 'done' | 'active' | 'pending' {
  const stepIdx   = STATUS_ORDER.findIndex((s) => step.statuses.includes(s))
  const curIdx    = STATUS_ORDER.indexOf(currentStatus)
  if (curIdx > stepIdx) return 'done'
  if (curIdx === stepIdx || step.statuses.includes(currentStatus)) return 'active'
  return 'pending'
}

export default function ProgressTracker({ state }: ProgressTrackerProps) {
  const isError = state.status === 'error'

  return (
    <section
      aria-label="Processing progress"
      className="glass rounded-2xl p-6 animate-slide-up"
    >
      {/* Header */}
      <div className="mb-5 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">
            {isError ? 'Something went wrong' : state.step}
          </h2>
          {state.status !== 'done' && !isError && (
            <p className="mt-0.5 text-sm text-slate-400">
              This may take a few minutes depending on the video length.
            </p>
          )}
        </div>

        {/* Progress badge */}
        {!isError && (
          <span
            aria-label={`${state.progress}% complete`}
            className={clsx(
              'flex-shrink-0 rounded-full px-3 py-1 text-sm font-mono font-semibold',
              state.status === 'done'
                ? 'bg-emerald-500/20 text-emerald-400'
                : 'bg-brand-500/15 text-brand-400',
            )}
          >
            {state.progress}%
          </span>
        )}
      </div>

      {/* Progress bar */}
      {!isError && (
        <div className="progress-track mb-6" role="progressbar" aria-valuenow={state.progress} aria-valuemin={0} aria-valuemax={100}>
          <div
            className="progress-fill"
            style={{ width: `${state.progress}%` }}
          />
        </div>
      )}

      {/* Error details */}
      {isError && state.error && (
        <div className="mb-5 rounded-xl border border-red-500/30 bg-red-500/10 p-4">
          <div className="flex items-center gap-2 text-red-400 mb-2">
            <XCircle size={16} aria-hidden="true" />
            <span className="font-medium text-sm">Error details</span>
          </div>
          <pre className="text-xs text-red-300/80 whitespace-pre-wrap break-all max-h-32 overflow-auto">
            {state.error}
          </pre>
        </div>
      )}

      {/* Step indicators */}
      <ol className="flex items-center justify-between gap-2" aria-label="Processing steps">
        {STEPS.map((step, idx) => {
          const stepState = isError ? 'pending' : getStepState(step, state.status)
          return (
            <li key={step.id} className="flex flex-1 items-center gap-0">
              <div className="flex flex-col items-center gap-1.5 flex-shrink-0">
                {/* Icon circle */}
                <div
                  aria-current={stepState === 'active' ? 'step' : undefined}
                  className={clsx(
                    'flex h-9 w-9 items-center justify-center rounded-full border-2 transition-all duration-500',
                    stepState === 'done' &&
                      'border-emerald-500 bg-emerald-500/20 text-emerald-400',
                    stepState === 'active' &&
                      'border-brand-500 bg-brand-500/20 text-brand-400',
                    stepState === 'pending' &&
                      'border-slate-600 bg-transparent text-slate-600',
                  )}
                >
                  {stepState === 'done' ? (
                    <CheckCircle2 size={16} aria-hidden="true" />
                  ) : stepState === 'active' ? (
                    <Loader2 size={16} className="animate-spin" aria-hidden="true" />
                  ) : (
                    <Circle size={16} aria-hidden="true" />
                  )}
                </div>

                {/* Label */}
                <span
                  className={clsx(
                    'text-center text-xs font-medium transition-colors duration-300',
                    stepState === 'done'   && 'text-emerald-400',
                    stepState === 'active' && 'text-brand-400',
                    stepState === 'pending' && 'text-slate-600',
                  )}
                >
                  {step.label}
                </span>
              </div>

              {/* Connector line (not after last) */}
              {idx < STEPS.length - 1 && (
                <div
                  aria-hidden="true"
                  className={clsx(
                    'mb-4 h-0.5 flex-1 rounded-full transition-all duration-700',
                    getStepState(STEPS[idx + 1], state.status) !== 'pending' || stepState === 'done'
                      ? 'bg-gradient-to-r from-emerald-500/60 to-brand-500/40'
                      : 'bg-slate-700',
                  )}
                />
              )}
            </li>
          )
        })}
      </ol>
    </section>
  )
}
