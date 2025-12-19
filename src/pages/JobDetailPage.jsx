import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import JobResultPanel from '../components/jobs/JobResultPanel.jsx'
import JobStatusTracker from '../components/jobs/JobStatusTracker.jsx'
import Button from '../components/ui/Button.jsx'
import Card from '../components/ui/Card.jsx'
import InlineAlert from '../components/ui/InlineAlert.jsx'
import { useJobs } from '../state/jobs/JobsContext.jsx'
import useJobPolling from '../state/jobs/useJobPolling.js'

export default function JobDetailPage() {
  const { jobId } = useParams()
  const { state, actions } = useJobs()
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!jobId) return
    actions.setActiveJob(jobId)
  }, [actions, jobId])

  useJobPolling(jobId, { enabled: true })

  useEffect(() => {
    const run = async () => {
      if (!jobId) return
      if (state.jobsById[jobId]) return

      setLoading(true)
      try {
        await actions.refreshJob(jobId)
      } catch (err) {
        void err
      } finally {
        setLoading(false)
      }
    }

    run()
  }, [actions, jobId, state.jobsById])

  const job = jobId ? state.jobsById[jobId] : null

  return (
    <div className="stack">
      <Card
        title="Job details"
        description="View job status and result output."
        actions={
          <div className="inlineActions">
            <Link className="btn btn--ghost btn--md" to="/jobs">
              Back to jobs
            </Link>
            <Button
              variant="secondary"
              disabled={!jobId || loading}
              onClick={async () => {
                if (!jobId) return
                setLoading(true)
                try {
                  await actions.refreshJob(jobId)
                } catch (err) {
                  void err
                } finally {
                  setLoading(false)
                }
              }}
            >
              {loading ? 'Refreshing…' : 'Refresh'}
            </Button>
          </div>
        }
      >
        {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}

        {!job ? (
          <div className="emptyState">{jobId ? 'Loading job…' : 'Missing job id.'}</div>
        ) : (
          <>
            <div className="jobMeta">
              <div>
                <div className="jobMeta__label">Job ID</div>
                <div className="jobMeta__value">{job.id}</div>
              </div>
              <div>
                <div className="jobMeta__label">Type</div>
                <div className="jobMeta__value">{job.type}</div>
              </div>
            </div>

            <JobStatusTracker job={job} />

            {job.input && (
              <details className="details">
                <summary>Input</summary>
                <pre className="codeBlock">{JSON.stringify(job.input, null, 2)}</pre>
              </details>
            )}
          </>
        )}
      </Card>

      <JobResultPanel job={job} />
    </div>
  )
}
