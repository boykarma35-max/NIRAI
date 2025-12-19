import { createId } from '../utils/id.js'

const DEFAULT_POLLING_URL = 'https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4'

const mockDb = {
  jobs: new Map()
}

function shouldUseMockApi() {
  const useMockFlag = import.meta.env.VITE_USE_MOCK_API
  const baseUrl = import.meta.env.VITE_API_BASE_URL

  if (useMockFlag === 'true') return true
  if (useMockFlag === 'false') return false

  return !baseUrl
}

function normalizeJob(job) {
  return {
    id: job.id,
    type: job.type,
    status: job.status,
    progress: job.progress ?? null,
    input: job.input ?? null,
    result: job.result ?? null,
    error: job.error ?? null,
    createdAt: job.createdAt ?? Date.now(),
    updatedAt: job.updatedAt ?? Date.now()
  }
}

async function apiRequest(path, options) {
  const baseUrl = import.meta.env.VITE_API_BASE_URL
  if (!baseUrl) throw new Error('Missing VITE_API_BASE_URL')

  const res = await fetch(`${baseUrl.replace(/\/$/, '')}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options?.headers || {})
    },
    ...options
  })

  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `Request failed: ${res.status}`)
  }

  const data = await res.json()
  return normalizeJob(data)
}

function startMockSimulation(jobId) {
  const job = mockDb.jobs.get(jobId)
  if (!job) return

  setTimeout(() => {
    const next = mockDb.jobs.get(jobId)
    if (!next || next.status !== 'queued') return

    next.status = 'processing'
    next.progress = Math.max(next.progress ?? 0, 5)
    next.updatedAt = Date.now()

    const interval = setInterval(() => {
      const current = mockDb.jobs.get(jobId)
      if (!current || current.status !== 'processing') {
        clearInterval(interval)
        return
      }

      const inc = 10 + Math.round(Math.random() * 15)
      current.progress = Math.min(100, (current.progress ?? 0) + inc)
      current.updatedAt = Date.now()

      if (current.progress >= 100) {
        current.status = 'completed'
        current.updatedAt = Date.now()

        if (current.type === 'image-generation') {
          current.result = {
            imageUrl: `https://picsum.photos/seed/${encodeURIComponent(jobId)}/1024/768`,
            suggestedFileName: `${current.type}-${jobId}.png`
          }
        } else {
          current.result = {
            videoUrl: DEFAULT_POLLING_URL,
            suggestedFileName: `${current.type}-${jobId}.mp4`
          }
        }

        clearInterval(interval)
      }
    }, 700)
  }, 500)
}

async function mockSubmitJob({ type, input }) {
  const id = createId('job')
  const now = Date.now()
  const job = normalizeJob({
    id,
    type,
    status: 'queued',
    progress: 0,
    input,
    createdAt: now,
    updatedAt: now
  })

  mockDb.jobs.set(id, job)
  startMockSimulation(id)

  return normalizeJob(job)
}

async function mockGetJob(jobId) {
  const job = mockDb.jobs.get(jobId)
  if (!job) throw new Error('Job not found')
  return normalizeJob(job)
}

async function mockListJobs() {
  return [...mockDb.jobs.values()]
    .map(normalizeJob)
    .sort((a, b) => b.createdAt - a.createdAt)
}

export async function submitJob({ type, input }) {
  if (shouldUseMockApi()) return mockSubmitJob({ type, input })

  return apiRequest('/jobs', {
    method: 'POST',
    body: JSON.stringify({ type, input })
  })
}

export async function getJob(jobId) {
  if (shouldUseMockApi()) return mockGetJob(jobId)
  return apiRequest(`/jobs/${encodeURIComponent(jobId)}`)
}

export async function listJobs() {
  if (shouldUseMockApi()) return mockListJobs()

  const baseUrl = import.meta.env.VITE_API_BASE_URL
  const res = await fetch(`${baseUrl.replace(/\/$/, '')}/jobs`)
  if (!res.ok) throw new Error(`Request failed: ${res.status}`)
  const data = await res.json()
  if (!Array.isArray(data)) throw new Error('Invalid response for listJobs')
  return data.map(normalizeJob)
}
