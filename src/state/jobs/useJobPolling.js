import { useEffect, useRef } from 'react'
import { useJobs } from './JobsContext.jsx'

const TERMINAL_STATUSES = new Set(['completed', 'failed', 'canceled'])

export default function useJobPolling(jobId, { enabled = true, intervalMs = 1200 } = {}) {
  const { actions, state } = useJobs()
  const timerRef = useRef(null)
  const status = jobId ? state.jobsById[jobId]?.status : null

  useEffect(() => {
    if (!enabled || !jobId) return
    if (status && TERMINAL_STATUSES.has(status)) return

    const tick = async () => {
      try {
        await actions.refreshJob(jobId)
      } catch (err) {
        void err
      }
    }

    tick()

    timerRef.current = setInterval(tick, intervalMs)
    return () => {
      if (timerRef.current) clearInterval(timerRef.current)
      timerRef.current = null
    }
  }, [actions, enabled, intervalMs, jobId, status])
}
