import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../ui/Button.jsx'
import Card from '../ui/Card.jsx'
import Field from '../ui/Field.jsx'
import Input from '../ui/Input.jsx'
import Select from '../ui/Select.jsx'
import TextArea from '../ui/TextArea.jsx'
import InlineAlert from '../ui/InlineAlert.jsx'
import { useJobs } from '../../state/jobs/JobsContext.jsx'

export default function TextToVideoForm() {
  const navigate = useNavigate()
  const { actions, state } = useJobs()

  const [prompt, setPrompt] = useState('')
  const [seconds, setSeconds] = useState('4')
  const [aspectRatio, setAspectRatio] = useState('16:9')
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    if (!prompt.trim()) return

    setSubmitting(true)
    try {
      const job = await actions.submitJob({
        type: 'text-to-video',
        input: {
          prompt,
          seconds: Number(seconds),
          aspectRatio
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
      title="Text → Video"
      description="Enter a prompt to generate a video. This is wired for real API integration, but runs in mock mode by default."
    >
      {state.lastError && <InlineAlert tone="danger">{state.lastError}</InlineAlert>}

      <form className="form" onSubmit={onSubmit}>
        <Field label="Prompt" htmlFor="prompt" hint="Be specific: scene, style, camera, motion">
          <TextArea
            id="prompt"
            name="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="A wide shot of an astronaut walking through a neon-lit rainforest..."
            required
            rows={5}
          />
        </Field>

        <div className="formRow">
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

          <Field label="Aspect ratio" htmlFor="aspectRatio">
            <Select
              id="aspectRatio"
              name="aspectRatio"
              value={aspectRatio}
              onChange={(e) => setAspectRatio(e.target.value)}
              options={[
                { value: '16:9', label: '16:9 (landscape)' },
                { value: '9:16', label: '9:16 (portrait)' },
                { value: '1:1', label: '1:1 (square)' }
              ]}
            />
          </Field>
        </div>

        <div className="formActions">
          <Button type="submit" disabled={submitting || !prompt.trim()}>
            {submitting ? 'Submitting…' : 'Create job'}
          </Button>
        </div>
      </form>
    </Card>
  )
}
