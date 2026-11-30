import { useEffect, useRef, useState } from 'react'
import { api } from './api'
import { MAX_PHOTO_BYTES, movePhoto } from './photos'
import { Message, PropertyPhoto } from './Ui'

export default function PhotoEditor({ photos, onChange, disabled, onBusyChange }) {
  const controller = useRef(null)
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState('')
  const [error, setError] = useState('')

  useEffect(() => () => {
    controller.current?.abort()
    onBusyChange(false)
  }, [onBusyChange])

  async function upload(event) {
    const files = [...event.target.files]
    event.target.value = ''
    if (!files.length) return
    const request = new AbortController()
    controller.current = request
    setBusy(true)
    onBusyChange(true)
    setError('')
    const uploaded = []
    try {
      for (const [index, file] of files.entries()) {
        if (request.signal.aborted) break
        setProgress(`Uploading photo ${index + 1} of ${files.length}…`)
        try {
          if (file.size > MAX_PHOTO_BYTES) throw new Error('Each photo must be 10 MiB or smaller.')
          const body = new FormData()
          body.append('photo', file)
          const result = await api('/hosts/me/photos', { method: 'POST', body, signal: request.signal })
          if (request.signal.aborted) break
          uploaded.push(result.url)
          onChange([...photos, ...uploaded])
        } catch (err) {
          if (request.signal.aborted) break
          setError(current => `${current}${current ? ' ' : ''}${file.name}: ${err.message}`)
        }
      }
    } finally {
      if (!request.signal.aborted) {
        setBusy(false)
        onBusyChange(false)
        setProgress('')
      }
    }
  }

  return <fieldset className="photo-editor" disabled={disabled || busy}>
    <legend>Listing photos</legend>
    <label>Upload photos<input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={upload} /></label>
    <p className="muted">JPEG, PNG, or WebP; up to 10 MiB and 20 megapixels per photo. The first photo is the cover. Use Move earlier / Move later to set the carousel order, then save the listing.</p>
    <Message error={error} />
    {progress && <p role="status">{progress}</p>}
    <ol className="photo-editor-list">
      {photos.map((src, index) => <li key={`${src}-${index}`}>
        <PropertyPhoto src={src} alt={`Listing photo ${index + 1}`} />
        <div><strong>{index === 0 ? '1 · Cover photo' : `Photo ${index + 1}`}</strong>
          <div className="row-actions">
            <button type="button" disabled={index === 0} aria-label={`Move photo ${index + 1} earlier`} onClick={() => onChange(movePhoto(photos, index, -1))}>Move earlier</button>
            <button type="button" disabled={index === photos.length - 1} aria-label={`Move photo ${index + 1} later`} onClick={() => onChange(movePhoto(photos, index, 1))}>Move later</button>
            <button type="button" className="danger-outline" aria-label={`Remove photo ${index + 1}`} onClick={() => onChange(photos.filter((_, position) => position !== index))}>Remove</button>
          </div>
        </div>
      </li>)}
    </ol>
    {!photos.length && <p>No photos yet. You can select multiple files at once.</p>}
  </fieldset>
}
