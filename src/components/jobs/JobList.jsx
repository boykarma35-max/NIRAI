import { Link } from 'react-router-dom'
import JobStatusBadge from './JobStatusBadge.jsx'

function formatDate(ts) {
  try {
    return new Date(ts).toLocaleString()
  } catch {
    return String(ts)
  }
}

export default function JobList({ jobs }) {
  if (!jobs?.length) {
    return <div className="emptyState">No jobs yet. Create one from the generation pages.</div>
  }

  return (
    <div className="table">
      <div className="table__header">
        <div className="table__cell">Job</div>
        <div className="table__cell">Type</div>
        <div className="table__cell">Created</div>
        <div className="table__cell">Status</div>
      </div>

      {jobs.map((job) => (
        <div key={job.id} className="table__row">
          <div className="table__cell table__cell--strong">
            <Link className="link" to={`/jobs/${job.id}`}>
              {job.id}
            </Link>
          </div>
          <div className="table__cell">{job.type}</div>
          <div className="table__cell">{formatDate(job.createdAt)}</div>
          <div className="table__cell">
            <JobStatusBadge status={job.status} />
          </div>
        </div>
      ))}
    </div>
  )
}
