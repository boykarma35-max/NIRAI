import Card from '../ui/Card.jsx'
import VideoDownloadButton from './VideoDownloadButton.jsx'

export default function VideoDownloadInterface({ jobs }) {
  const videoJobs = (jobs || []).filter(
    (j) => j.status === 'completed' && (j.result?.videoUrl || j.type === 'text-to-video' || j.type === 'image-to-video')
  )

  return (
    <Card
      title="Video downloads"
      description="Download completed video jobs. In production this will point at your storage/CDN URLs."
    >
      {!videoJobs.length ? (
        <div className="emptyState">No completed video jobs yet.</div>
      ) : (
        <div className="downloads">
          {videoJobs.map((job) => (
            <div key={job.id} className="downloads__item">
              <div className="downloads__meta">
                <div className="downloads__title">{job.id}</div>
                <div className="downloads__sub">{job.type}</div>
              </div>
              <VideoDownloadButton url={job.result?.videoUrl} fileName={job.result?.suggestedFileName} />
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}
