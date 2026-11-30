import { useEffect, useState } from 'react'
import { api } from './api'
import { Message } from './Ui'

const weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
const dayLabel = day => day[0].toUpperCase() + day.slice(1)
const timezones = ['UTC', ...(Intl.supportedValuesOf ? Intl.supportedValuesOf('timeZone') : ['America/Los_Angeles', 'America/Denver', 'America/Chicago', 'America/New_York'])]

export function HostProfileForm() {
  const [form, setForm] = useState(null)
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [feedback, setFeedback] = useState('')
  const [busy, setBusy] = useState(false)
  const [loadAttempt, setLoadAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    api('/hosts/me/profile', { signal: controller.signal }).then(profile => {
      if (!profile.phone && !profile.contactEmail) profile.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
      setForm(profile)
    }).catch(err => { if (!controller.signal.aborted) setError(err.message) })
    return () => controller.abort()
  }, [loadAttempt])

  function setHours(day, hours) {
    setForm(current => ({ ...current, weeklyAvailability: { ...current.weeklyAvailability, [day]: hours } }))
  }

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setFieldErrors({})
    setFeedback('')
    try {
      setForm(await api('/hosts/me/profile', { method: 'PUT', body: JSON.stringify(form) }))
      setFeedback('Your contact details and weekly hours were saved.')
    } catch (err) {
      setError(Object.values(err.fieldErrors || {}).join('. ') || err.message)
      setFieldErrors(err.fieldErrors || {})
    } finally { setBusy(false) }
  }

  return <>
    <header className="page-heading workspace-heading"><div><h1>Contact & hours</h1><p>Let confirmed guests know how and when to reach you.</p></div></header>
    <Message error={error} />
    {feedback && <p className="success-message" role="status">{feedback}</p>}
    {!form ? error ? <button onClick={() => { setError(''); setLoadAttempt(value => value + 1) }}>Try again</button> : <p role="status">Loading your profile…</p> :
      <section className="form-card host-profile">
        <form onSubmit={submit}>
          <fieldset disabled={busy}>
            <legend>Guest contact details</legend>
            <p className="muted">Only guests with a confirmed booking can see these details and your contact hours. This schedule applies to you across all your properties and does not change booking availability.</p>
            <div className="form-row">
              <label>Contact email<input type="email" value={form.contactEmail} maxLength={255} required autoComplete="email" aria-invalid={Boolean(fieldErrors.contactEmail)} onChange={event => setForm({ ...form, contactEmail: event.target.value })} />{fieldErrors.contactEmail && <small className="field-error">{fieldErrors.contactEmail}</small>}</label>
              <label>Phone number<input type="tel" value={form.phone} maxLength={30} required autoComplete="tel" aria-invalid={Boolean(fieldErrors.phone)} onChange={event => setForm({ ...form, phone: event.target.value })} />{fieldErrors.phone && <small className="field-error">{fieldErrors.phone}</small>}</label>
            </div>
            <label>Timezone<input list="host-timezones" value={form.timezone} maxLength={100} required aria-invalid={Boolean(fieldErrors.timezone)} onChange={event => setForm({ ...form, timezone: event.target.value })} placeholder="America/Los_Angeles" />{fieldErrors.timezone && <small className="field-error">{fieldErrors.timezone}</small>}</label>
            <datalist id="host-timezones">{timezones.map(zone => <option key={zone} value={zone} />)}</datalist>
          </fieldset>
          <fieldset disabled={busy}>
            <legend>Weekly contact hours</legend>
            <p className="muted">All times use your selected timezone. Choose one time window per day, ending later the same day.</p>
            {weekdays.map(day => {
              const hours = form.weeklyAvailability[day]
              return <div className="host-hours-row" key={day}>
                <label className="host-day-toggle"><input type="checkbox" checked={hours !== null} onChange={event => setHours(day, event.target.checked ? { start: '09:00', end: '17:00' } : null)} />{dayLabel(day)}</label>
                {hours ? <>
                  <label>From<input type="time" aria-label={`${dayLabel(day)} from`} required value={hours.start} onChange={event => setHours(day, { ...hours, start: event.target.value })} /></label>
                  <label>Until<input type="time" aria-label={`${dayLabel(day)} until`} required min={hours.start} value={hours.end} onChange={event => setHours(day, { ...hours, end: event.target.value })} /></label>
                </> : <span className="muted">Unavailable</span>}
              </div>
            })}
          </fieldset>
          <button className="primary" disabled={busy}>{busy ? 'Saving…' : 'Save contact & hours'}</button>
        </form>
      </section>}
  </>
}

export function HostContact({ bookingId }) {
  const [contact, setContact] = useState(undefined)
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function showContact() {
    if (open) { setOpen(false); return }
    setBusy(true)
    setError('')
    try {
      setContact(await api(`/bookings/${bookingId}/host-contact`))
      setOpen(true)
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  return <div className="host-contact">
    <button disabled={busy} aria-expanded={open} onClick={showContact}>{busy ? 'Loading contact…' : open ? 'Hide host contact' : 'Contact host'}</button>
    <Message error={error} />
    {open && (contact ? <section aria-label="Host contact details">
      <h3>{contact.name}</h3>
      <p><a href={`mailto:${contact.contactEmail}`}>{contact.contactEmail}</a></p>
      <p><a href={`tel:${contact.phone.replace(/[^+0-9]/g, '')}`}>{contact.phone}</a></p>
      <h4>Contact hours · {contact.timezone}</h4>
      <dl>{weekdays.map(day => <div key={day}><dt>{dayLabel(day)}</dt><dd>{contact.weeklyAvailability[day] ? `${contact.weeklyAvailability[day].start}–${contact.weeklyAvailability[day].end}` : 'Unavailable'}</dd></div>)}</dl>
    </section> : <p role="status">Your host hasn’t shared contact details yet.</p>)}
  </div>
}
