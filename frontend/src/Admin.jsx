import { useEffect, useState } from 'react'
import { api } from './api'
import { ConfirmDialog, Message, price, PhotoCarousel, Status } from './Ui'

export function AdminListings() {
  const [listings, setListings] = useState(null)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [busy, setBusy] = useState(null)
  const [confirmation, setConfirmation] = useState(null)
  const [loadAttempt, setLoadAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    api('/admin/listings', { signal: controller.signal })
      .then(setListings)
      .catch(err => {
        if (!controller.signal.aborted) setError(err.message)
      })
    return () => controller.abort()
  }, [loadAttempt])

  async function moderate(listing, action) {
    setConfirmation(null)
    setBusy(listing.id)
    setError('')
    setFeedback('')
    try {
      if (action === 'remove') {
        await api(`/admin/listings/${listing.id}`, { method: 'DELETE' })
        setListings(current => current.filter(row => row.id !== listing.id))
      } else {
        const updated = await api(`/admin/listings/${listing.id}/${action}`, { method: 'POST' })
        setListings(current => current.map(row => row.id === listing.id ? updated : row))
      }
      setFeedback(`${listing.name} was ${{ approve: 'approved', reject: 'rejected', remove: 'removed' }[action]}.`)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <>
      <header className="page-heading workspace-heading">
        <div>
          <h1>Listing moderation</h1>
          <p>Review host submissions and remove incomplete or inaccurate listings.</p>
        </div>
      </header>
      <div role="status" aria-live="polite">
        {feedback && <p className="success-message">{feedback}</p>}
      </div>
      <Message error={error} />
      <section className="workspace-panel" aria-labelledby="listings-title">
        <div className="workspace-panel-header">
          <h2 id="listings-title">All listings</h2>
          {listings && <span className="queue-count">{listings.filter(row => row.status === 'PENDING_APPROVAL').length} pending</span>}
        </div>
        {!listings && (error ? (
          <div className="workspace-empty">
            <button onClick={() => { setError(''); setLoadAttempt(attempt => attempt + 1) }}>Try again</button>
          </div>
        ) : <p className="workspace-empty" role="status">Loading listings…</p>)}
        {listings?.length === 0 && (
          <div className="workspace-empty">
            <h3>No listings to manage</h3>
            <p>New host submissions will appear here.</p>
          </div>
        )}
        {listings?.map(listing => (
          <article className="moderation-row" key={listing.id} aria-busy={busy === listing.id}>
            <PhotoCarousel photos={listing.photoUrls} name={listing.name} className="moderation-photo" />
            <div className="moderation-content">
              <Status value={listing.status} />
              <h3>{listing.name}</h3>
              <p className="moderation-address">{listing.address}, {listing.city}, {listing.state} {listing.zipCode}</p>
              <p>{listing.description}</p>
              <dl className="moderation-facts">
                <div><dt>Nightly rate</dt><dd>{price(listing.pricePerNightCents)}</dd></div>
                <div><dt>Capacity</dt><dd>{listing.maxGuests} {listing.maxGuests === 1 ? 'guest' : 'guests'}</dd></div>
                <div><dt>Check-in / checkout</dt><dd>{listing.checkInTime} / {listing.checkOutTime}</dd></div>
                <div><dt>Amenities</dt><dd>{listing.amenities.length ? listing.amenities.join(', ') : 'None listed'}</dd></div>
              </dl>
              <div className="row-actions">
                {listing.status === 'PENDING_APPROVAL' && <>
                  <button className="primary" disabled={busy !== null} onClick={() => moderate(listing, 'approve')}>Approve</button>
                  <button className="danger-outline" disabled={busy !== null} onClick={() => setConfirmation({ listing, action: 'reject' })}>Reject</button>
                </>}
                <button className="danger-outline" disabled={busy !== null} onClick={() => setConfirmation({ listing, action: 'remove' })}>Remove</button>
              </div>
            </div>
          </article>
        ))}
      </section>
      {confirmation && (
        <ConfirmDialog
          title={confirmation.action === 'remove' ? 'Remove listing?' : 'Reject listing?'}
          action={confirmation.action === 'remove' ? 'Remove listing' : 'Reject listing'}
          onClose={() => setConfirmation(null)}
          onConfirm={() => moderate(confirmation.listing, confirmation.action)}
        >
          {confirmation.listing.name} {confirmation.action === 'remove'
            ? 'will no longer appear in customer search or accept new bookings. Existing bookings will be preserved.'
            : 'will be removed from the review queue and stay out of customer search.'}
        </ConfirmDialog>
      )}
    </>
  )
}
