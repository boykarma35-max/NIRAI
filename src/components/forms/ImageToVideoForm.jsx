import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../ui/Button.jsx'
import Card from '../ui/Card.jsx'
import Field from '../ui/Field.jsx'
import Input from '../ui/Input.jsx'
import TextArea from '../ui/TextArea.jsx'
import InlineAlert from '../ui/InlineAlert.jsx'
import { useJobs } from '../../state/jobs/JobsContext.jsx'

export default function ImageToVideoForm() {
  const navigate = useNavigate()
  const { actions, state } = useJobs()

  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [prompt, setPrompt] = useState('')
  const [seconds, setSeconds] = useState('4')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null)
      return
    }

    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const onSubmit = async (e) => {
    e.preventDefault()
    if (!file) return

    setSubmitting(true)
    try {
      const job = await actions.submitJob({
        type: 'image-to-video',
        input: {
          prompt,
          seconds: Number(seconds),
          image: {
            name: file.name,
            size: file.size,
            type: file.type
          }
        }
      })

      navigate(`/jobs/${job.id}`)
    } catch (err) {
      void err
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Card
      title="Image → Video"
      description="Upload an image and generate a short video. The API integration is stubbed; jobs are simulated locally by default."
    >
      {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}

      <form className="form" onSubmit={onSubmit}>
        <Field label="Source image" htmlFor="image">
          <input
            id="image"
            name="image"
            className="input"
            type="file"
            accept="image/*"
            required
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </Field>

        {previewUrl && (
          <div className="mediaPreview">
            <img className="mediaPreview__img" src={previewUrl} alt="Selected image preview" />
          </div>
        )}

        <Field label="Prompt" htmlFor="prompt" hint="Optional: describe motion, camera, and style">
          <TextArea
            id="prompt"
            name="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="A cinematic dolly-in, soft lighting, shallow depth of field..."
          />
        </Field>

        <Field label="Duration (seconds)" htmlFor="seconds">
          <Input
            id="seconds"
            name="seconds"
            type="number"
            value={seconds}
            onChange={(e) => setSeconds(e.target.value)}
            required
          />
        </Field>

        <div className="formActions">
          <Button type="submit" disabled={submitting || !file}>
            {submitting ? 'Submitting…' : 'Create job'}
          </Button>
        </div>
      </form>
    </Card>
  )
}
