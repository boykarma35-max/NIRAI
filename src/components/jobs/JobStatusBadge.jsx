const LABELS = {
  queued: 'Queued',
  processing: 'Processing',
  completed: 'Completed',
  failed: 'Failed',
  canceled: 'Canceled'
}

export default function JobStatusBadge({ status }) {
  const label = LABELS[status] || status
  return <span className={`status status--${status || 'unknown'}`}>{label}</span>
}
