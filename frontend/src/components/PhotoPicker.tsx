import { useEffect, useState } from 'react'
import { useToast } from '../toast-context'

const LIMIT = 5 * 1024 * 1024

// Chooses a picture from the device and shows it before it is saved.
export function PhotoPicker({
  label,
  current,
  onPick,
}: {
  label: string
  current?: string
  onPick: (file: File | null) => void
}) {
  const [preview, setPreview] = useState('')
  const toast = useToast()

  useEffect(() => () => URL.revokeObjectURL(preview), [preview])

  return (
    <label>
      {label}
      {(preview || current) && <img className="preview" src={preview || current} alt="" />}
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={(event) => {
          let file = event.target.files?.[0] ?? null
          if (file && file.size > LIMIT) {
            toast('The picture must be 5 MB or smaller', 'error')
            event.target.value = ''
            file = null
          }
          setPreview(file ? URL.createObjectURL(file) : '')
          onPick(file)
        }}
      />
      <span className="note">JPG, PNG or WebP, up to 5 MB</span>
    </label>
  )
}
