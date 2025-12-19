import JobProgressBar from './JobProgressBar.jsx'
import JobStatusBadge from './JobStatusBadge.jsx'

export default function JobStatusTracker({ job }) {
  if (!job) return null

  return (
    <div className="jobTracker">
      <div className="jobTracker__row">
        <div className="jobTracker__meta">
          <div className="jobTracker__title">Job status</div>
          <div className="jobTracker__sub">{job.type}</div>
        </div>
        <JobStatusBadge status={job.status} />
      </div>

      <JobProgressBar value={job.progress} />

      {job.error && <div className="jobTracker__error">{job.error}</div>}
    </div>
  )
}
