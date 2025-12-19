import { useState } from 'react'
import Button from '../ui/Button.jsx'

async function downloadFile(url, fileName) {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`Download failed: ${res.status}`)
  const blob = await res.blob()

  const objectUrl = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = objectUrl
  a.download = fileName || 'download'
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(objectUrl)
}

export default function VideoDownloadButton({ url, fileName, variant = 'secondary' }) {
  const [busy, setBusy] = useState(false)

  const onDownload = async () => {
    if (!url) return

    setBusy(true)
    try {
      await downloadFile(url, fileName)
    } catch {
      window.open(url, '_blank', 'noopener,noreferrer')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Button variant={variant} disabled={!url || busy} onClick={onDownload}>
      {busy ? 'Downloading…' : 'Download'}
    </Button>
  )
}
