import Card from '../ui/Card.jsx'
import VideoDownloadButton from '../video/VideoDownloadButton.jsx'

export default function JobResultPanel({ job }) {
  if (!job?.result) return null

  const { videoUrl, imageUrl, suggestedFileName } = job.result

  if (videoUrl) {
    return (
      <Card
        title="Result"
        description="When wired to the backend, this will show the generated video returned by the job."
        actions={<VideoDownloadButton url={videoUrl} fileName={suggestedFileName} />}
      >
        <div className="mediaPreview">
          <video className="mediaPreview__video" src={videoUrl} controls />
        </div>
      </Card>
    )
  }

  if (imageUrl) {
    return (
      <Card
        title="Result"
        description="When wired to the backend, this will show the generated image returned by the job."
        actions={
          <a className="btn btn--secondary btn--md" href={imageUrl} target="_blank" rel="noreferrer">
            Open image
          </a>
        }
      >
        <div className="mediaPreview">
          <img className="mediaPreview__img" src={imageUrl} alt="Generated" />
        </div>
      </Card>
    )
  }

  return null
}
