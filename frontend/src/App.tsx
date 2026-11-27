import { useEffect, useRef, useState } from 'react'
import './App.css'
import { createJob, getJob, type JobStatus, type Stage } from './api'

const STAGE_LABELS: Record<Stage, string> = {
  queued: 'Queued…',
  downloading: 'Downloading video…',
  transcribing: 'Transcribing audio…',
  analyzing: 'Finding highlights…',
  clipping: 'Rendering vertical clips…',
  done: 'Done',
  error: 'Error',
}

const STAGE_ORDER: Stage[] = [
  'downloading',
  'transcribing',
  'analyzing',
  'clipping',
  'done',
]

function fmt(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

function App() {
  const [url, setUrl] = useState('')
  const [job, setJob] = useState<JobStatus | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const pollRef = useRef<number | null>(null)

  const busy =
    job != null && job.status !== 'done' && job.status !== 'error'

  useEffect(() => {
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current)
    }
  }, [])

  function startPolling(jobId: string) {
    if (pollRef.current) window.clearInterval(pollRef.current)
    pollRef.current = window.setInterval(async () => {
      try {
        const status = await getJob(jobId)
        setJob(status)
        if (status.status === 'done' || status.status === 'error') {
          if (pollRef.current) window.clearInterval(pollRef.current)
          pollRef.current = null
        }
      } catch {
        /* transient network error while polling; keep trying */
      }
    }, 2000)
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSubmitError(null)
    setJob(null)
    try {
      const jobId = await createJob(url.trim())
      setJob({
        job_id: jobId,
        status: 'queued',
        stage: 'queued',
        progress: 0,
        error: null,
        title: null,
        clips: [],
      })
      startPolling(jobId)
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : 'Something went wrong')
    }
  }

  return (
    <div className="page">
      <h1>🎬 Reel Clipper</h1>
      <p className="subtitle">
        Paste a YouTube link and get downloadable 30-second vertical clips.
      </p>

      <form onSubmit={onSubmit} className="url-form">
        <input
          type="url"
          placeholder="https://www.youtube.com/watch?v=…"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
          disabled={busy}
        />
        <button type="submit" disabled={busy || !url.trim()}>
          {busy ? 'Working…' : 'Generate clips'}
        </button>
      </form>

      {submitError && <p className="error">{submitError}</p>}

      {job && (
        <section className="status">
          {job.title && <h2 className="video-title">{job.title}</h2>}

          {job.status === 'error' ? (
            <p className="error">⚠️ {job.error ?? 'Processing failed.'}</p>
          ) : (
            <>
              <div className="stages">
                {STAGE_ORDER.map((stage) => {
                  const idx = STAGE_ORDER.indexOf(stage)
                  const current = STAGE_ORDER.indexOf(job.status)
                  const state =
                    current > idx || job.status === 'done'
                      ? 'complete'
                      : current === idx
                        ? 'active'
                        : 'pending'
                  return (
                    <div key={stage} className={`stage ${state}`}>
                      {STAGE_LABELS[stage]}
                    </div>
                  )
                })}
              </div>
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${Math.round(job.progress * 100)}%` }}
                />
              </div>
            </>
          )}
        </section>
      )}

      {job && job.clips.length > 0 && (
        <section className="clips">
          <h2>Clips</h2>
          <div className="clip-grid">
            {job.clips.map((clip, i) => (
              <div key={clip.id} className="clip-card">
                <video src={clip.download_url} controls preload="metadata" />
                <div className="clip-meta">
                  <span>
                    Clip {i + 1} · {fmt(clip.start)}–{fmt(clip.end)}
                  </span>
                  <a href={clip.download_url} download>
                    ⬇ Download
                  </a>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

export default App
