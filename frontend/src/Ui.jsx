import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { photoUrl } from './api'
import { carouselIndex } from './photos'

const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
const dateFormat = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeZone: 'UTC' })

export function price(cents) {
  return usd.format(cents / 100)
}

export function displayDate(date) {
  return dateFormat.format(new Date(date))
}

export function Message({ error }) {
  return error && <p className="error" role="alert">{error}</p>
}

export function PropertyPhoto({ src, className = '', loading = 'lazy', alt = '' }) {
  const [failedSrc, setFailedSrc] = useState(null)

  return (
    <div className={`property-photo ${className}`}>
      {src && src !== failedSrc ? (
        <img src={photoUrl(src)} alt={alt} loading={loading} onError={() => setFailedSrc(src)} />
      ) : (
        <span>Photo unavailable</span>
      )}
    </div>
  )
}

export function PhotoCarousel({ photos = [], name = 'Property', href, className = '', thumbnails = false }) {
  const [active, setActive] = useState(0)
  const current = Math.min(active, Math.max(0, photos.length - 1))
  const photo = <PropertyPhoto src={photos[current]} className="carousel-photo" alt={`${name}, photo ${current + 1}`} loading={thumbnails ? 'eager' : 'lazy'} />
  function step(direction) { setActive(carouselIndex(current + direction, photos.length)) }

  return <div className={`photo-gallery ${className}`} role="region" aria-roledescription="carousel" aria-label={`${name} photos`}>
    <div className={`photo-carousel ${thumbnails ? 'property-cover' : ''}`}>
      {href ? <Link className="carousel-photo-link" to={href} aria-label={`View ${name}`}>{photo}</Link> : photo}
      {photos.length > 0 && <span className="carousel-count" aria-live="polite">{current + 1} / {photos.length}</span>}
      {photos.length > 1 && <div className="carousel-controls">
        <button type="button" aria-label={`Previous photo of ${name}`} onClick={() => step(-1)}>←</button>
        <button type="button" aria-label={`Next photo of ${name}`} onClick={() => step(1)}>→</button>
      </div>}
    </div>
    {thumbnails && photos.length > 1 && <div className="property-thumbnails" aria-label="Choose a property photo">
      {photos.map((src, index) => <button type="button" key={`${src}-${index}`} aria-label={`View property photo ${index + 1}`} aria-pressed={current === index} onClick={() => setActive(index)}><PropertyPhoto src={src} /></button>)}
    </div>}
  </div>
}

const statusLabels = {
  PENDING_APPROVAL: 'Pending approval',
  APPROVED: 'Approved',
  REJECTED: 'Rejected',
  REMOVED: 'Removed',
  CONFIRMED: 'Confirmed',
  CANCELLED: 'Cancelled',
}

export function Status({ value }) {
  return <span className={`status status-${value.toLowerCase()}`}>{statusLabels[value]}</span>
}

export function ConfirmDialog({ title, children, action, onClose, onConfirm }) {
  const dialog = useRef(null)
  const cancel = useRef(null)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    cancel.current.focus()
    return () => element.close()
  }, [])

  return (
    <dialog ref={dialog} className="confirm-dialog" aria-label={title} onCancel={onClose}>
      <h2>{title}</h2>
      <p>{children}</p>
      <div className="dialog-actions">
        <button ref={cancel} onClick={onClose}>Keep it</button>
        <button className="danger" onClick={onConfirm}>{action}</button>
      </div>
    </dialog>
  )
}
