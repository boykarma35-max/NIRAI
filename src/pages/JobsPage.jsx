import { useEffect, useState } from 'react'
import Button from '../components/ui/Button.jsx'
import Card from '../components/ui/Card.jsx'
import InlineAlert from '../components/ui/InlineAlert.jsx'
import JobList from '../components/jobs/JobList.jsx'
import { useJobs } from '../state/jobs/JobsContext.jsx'

export default function JobsPage() {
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
    <Card
      title="Jobs"
      description="Track job status, progress, and results. In real mode this will sync from your backend."
      actions={
        <Button
          variant="secondary"
          onClick={async () => {
            setLoading(true)
            try {
              await actions.refreshJobs()
            } catch (err) {
              void err
            } finally {
              setLoading(false)
            }
          }}
          disabled={loading}
        >
          {loading ? 'Refreshing…' : 'Refresh'}
        </Button>
      }
    >
      {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}
      <JobList jobs={jobs} />
    </Card>
  )
}
