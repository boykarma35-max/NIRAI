import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../ui/Button.jsx'
import Card from '../ui/Card.jsx'
import Field from '../ui/Field.jsx'
import Select from '../ui/Select.jsx'
import TextArea from '../ui/TextArea.jsx'
import InlineAlert from '../ui/InlineAlert.jsx'
import { useJobs } from '../../state/jobs/JobsContext.jsx'

export default function ImageGenerationForm() {
  const navigate = useNavigate()
  const { actions, state } = useJobs()

  const [prompt, setPrompt] = useState('')
  const [style, setStyle] = useState('photorealistic')
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    if (!prompt.trim()) return

    setSubmitting(true)
    try {
      const job = await actions.submitJob({
        type: 'image-generation',
        input: {
          prompt,
          style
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
      title="Image Generation"
      description="Generate an image from a prompt. This page uses the same job system as video generation."
    >
      {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}

      <form className="form" onSubmit={onSubmit}>
        <Field label="Prompt" htmlFor="prompt" hint="Describe subject, lighting, composition, and mood">
          <TextArea
            id="prompt"
            name="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="A serene mountain lake at sunrise, misty atmosphere..."
            required
            rows={5}
          />
        </Field>

        <Field label="Style" htmlFor="style">
          <Select
            id="style"
            name="style"
            value={style}
            onChange={(e) => setStyle(e.target.value)}
            options={[
              { value: 'photorealistic', label: 'Photorealistic' },
              { value: 'illustration', label: 'Illustration' },
              { value: 'anime', label: 'Anime' },
              { value: 'pixel-art', label: 'Pixel art' }
            ]}
          />
        </Field>

        <div className="formActions">
          <Button type="submit" disabled={submitting || !prompt.trim()}>
            {submitting ? 'Submitting…' : 'Create job'}
          </Button>
        </div>
      </form>
    </Card>
  )
}
