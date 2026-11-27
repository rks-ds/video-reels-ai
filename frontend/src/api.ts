export interface Clip {
  id: string
  start: number
  end: number
  filename: string
  download_url: string
}

export type Stage =
  | 'queued'
  | 'downloading'
  | 'transcribing'
  | 'analyzing'
  | 'clipping'
  | 'done'
  | 'error'

export interface JobStatus {
  job_id: string
  status: Stage
  stage: Stage
  progress: number
  error: string | null
  title: string | null
  clips: Clip[]
}

export async function createJob(url: string): Promise<string> {
  const res = await fetch('/api/jobs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })
  if (!res.ok) {
    const detail = await res.json().catch(() => null)
    throw new Error(detail?.detail ?? 'Failed to start job')
  }
  const data = await res.json()
  return data.job_id as string
}

export async function getJob(jobId: string): Promise<JobStatus> {
  const res = await fetch(`/api/jobs/${jobId}`)
  if (!res.ok) throw new Error('Failed to fetch job status')
  return (await res.json()) as JobStatus
}
