export default function JobProgressBar({ value }) {
  const progress = typeof value === 'number' ? Math.max(0, Math.min(100, value)) : null

  return (
    <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress ?? undefined}>
      <div className="progress__bar" style={{ width: `${progress ?? 0}%` }} />
      <div className="progress__label">{progress === null ? '—' : `${progress}%`}</div>
    </div>
  )
}
