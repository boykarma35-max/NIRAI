import { useEffect, useState } from 'react'
import InlineAlert from '../components/ui/InlineAlert.jsx'
import VideoDownloadInterface from '../components/video/VideoDownloadInterface.jsx'
import { useJobs } from '../state/jobs/JobsContext.jsx'

export default function DownloadsPage() {
  const { state, actions } = useJobs()
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const run = async () => {
      setLoading(true)
      try {
        await actions.refreshJobs()
      } catch (err) {
        void err
      } finally {
        setLoading(false)
      }
    }

    run()
  }, [actions])

  const jobs = state.jobIds.map((id) => state.jobsById[id]).filter(Boolean)

  return (
    <div className="stack">
      {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}
      {loading && <InlineAlert tone="info">Loading jobs…</InlineAlert>}
      <VideoDownloadInterface jobs={jobs} />
    </div>
  )
}
