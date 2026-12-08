import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, Copy, ExternalLink } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { useCars } from '../hooks/useCars.js'
import { api } from '../lib/api.js'
import { business } from '../config/business.js'

const requiredFields = ['full_name', 'phone', 'car_slug', 'pickup_date', 'pickup_time', 'return_date', 'return_time', 'pickup_location', 'pickup_method', 'return_method']

function indiaDateNow() {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date())
  const value = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  return `${value.year}-${value.month}-${value.day}`
}

function toIndiaIso(date, time) {
  return new Date(`${date}T${time}:00+05:30`).toISOString()
}

function phoneIsValid(phone) {
  const value = phone.trim().replace(/[\s().-]/g, '')
  return /^(?:\+\d{8,15}|00\d{8,15}|0\d{10}|\d{10})$/.test(value)
}

function getCarName(car) {
  return car.display_name || car.name || [car.brand, car.model].filter(Boolean).join(' ')
}

function getErrorMessage(error) {
  return error.response?.data?.error?.message || 'We could not send your enquiry right now. Please try again shortly.'
}

function SuccessPanel({ result }) {
  const [copied, setCopied] = useState(false)
  const whatsappDigits = business.whatsapp.replace(/[^\d]/g, '')
  const copyReference = async () => {
    try {
      await navigator.clipboard.writeText(result.reference)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  return <section className="enquiry-success" aria-live="polite">
    <div className="success-icon"><Check size={21} /></div>
    <p className="eyebrow">ENQUIRY RECEIVED</p>
    <h1>Your journey is<br /><em>on its way.</em></h1>
    <p className="success-copy">We have saved your enquiry for {result.car_name}. The team will review your dates and confirm availability.</p>
    <div className="reference-card"><span>YOUR PRIVATE REFERENCE</span><strong>{result.reference}</strong><button type="button" onClick={copyReference} aria-label="Copy enquiry reference"><Copy size={15} />{copied ? 'Copied' : 'Copy'}</button></div>
    <p className="reference-note">Keep this reference safe. Use it to check your enquiry status; anyone with the reference can view its limited status details.</p>
      <div className="success-actions"><Link className="button button-primary" to="/enquiry/status">Check enquiry status <ArrowRight size={16} /></Link>
      {business.phone && <a className="text-link" href={`tel:${business.phone}`}>Call the team <ExternalLink size={14} /></a>}
      {!business.phone && whatsappDigits && <a className="text-link" href={`https://wa.me/${whatsappDigits}`} target="_blank" rel="noreferrer">WhatsApp the team <ExternalLink size={14} /></a>}
    </div>
  </section>
}

function EnquiryPage() {
  const { cars, loading: carsLoading, error: carsError, errorMessage: carsErrorMessage } = useCars()
  const [searchParams] = useSearchParams()
  const [form, setForm] = useState({
    full_name: '', phone: '', email: '', car_slug: searchParams.get('car') || '',
    pickup_date: '', pickup_time: '', return_date: '', return_time: '',
    pickup_location: '', return_location: '', pickup_method: 'customer', return_method: 'customer', message: '',
  })
  const [differentReturnLocation, setDifferentReturnLocation] = useState(false)
  const [errors, setErrors] = useState({})
  const [apiError, setApiError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const today = useMemo(indiaDateNow, [])
  const selectedCar = cars.find((car) => car.slug === form.car_slug)

  useEffect(() => {
    const requestedCar = searchParams.get('car')
    if (requestedCar) setForm((current) => ({ ...current, car_slug: requestedCar }))
  }, [searchParams])

  const setField = (field, value) => {
    setForm((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: '' }))
    setApiError('')
  }

  const validate = () => {
    const next = {}
    for (const field of requiredFields) {
      if (!String(form[field] || '').trim()) next[field] = 'This field is required.'
    }
    if (form.full_name.trim().length > 160) next.full_name = 'Please keep your name under 160 characters.'
    if (form.phone && !phoneIsValid(form.phone)) next.phone = 'Enter a 10 digit Indian phone number or an international number with country code.'
    if (form.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) next.email = 'Enter a valid email address.'
    if (form.message.length > 2000) next.message = 'Please keep your message under 2,000 characters.'
    if (differentReturnLocation && !form.return_location.trim()) next.return_location = 'Enter the return location.'

    const pickup = form.pickup_date && form.pickup_time ? new Date(toIndiaIso(form.pickup_date, form.pickup_time)) : null
    const returned = form.return_date && form.return_time ? new Date(toIndiaIso(form.return_date, form.return_time)) : null
    if (pickup && pickup.getTime() <= Date.now()) next.pickup_time = 'Pickup must be in the future (India time).'
    if (pickup && returned && returned <= pickup) next.return_time = 'Return must be after pickup.'
    if (cars.length && form.car_slug && !cars.some((car) => car.slug === form.car_slug)) next.car_slug = 'Choose a vehicle from the current catalogue.'
    setErrors(next)
    return Object.keys(next).length === 0
  }

  const submit = async (event) => {
    event.preventDefault()
    if (!validate()) return
    setSubmitting(true)
    setApiError('')
    try {
      const { data } = await api.post('/enquiries', {
        full_name: form.full_name.trim(),
        phone: form.phone.trim(),
        email: form.email.trim() || undefined,
        car_slug: form.car_slug,
        pickup_at: toIndiaIso(form.pickup_date, form.pickup_time),
        return_at: toIndiaIso(form.return_date, form.return_time),
        pickup_location: form.pickup_location.trim(),
        return_location: differentReturnLocation ? form.return_location.trim() : undefined,
        pickup_method: form.pickup_method,
        return_method: form.return_method,
        message: form.message.trim() || undefined,
      })
      setResult(data.data)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      setApiError(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  if (result) return <main className="enquiry-page page-pad"><SuccessPanel result={result} /></main>

  return <main className="enquiry-page page-pad">
    <Link to="/cars" className="back-link"><ArrowLeft size={15} /> Back to the cars</Link>
    <div className="enquiry-heading"><p className="eyebrow">TELL US ABOUT YOUR PLANS · TIMES IN IST</p><h1>Plan your<br /><em>journey.</em></h1><p>Send a few details and the team will check the vehicle and dates with you. Sending an enquiry does not confirm a rental.</p></div>
    <form className="enquiry-form" onSubmit={submit} noValidate>
      <section className="form-section"><div className="form-section-title"><span>01</span><h2>Your details</h2></div><div className="form-grid">
        <label className="field"><span>Full name <b>*</b></span><input autoComplete="name" value={form.full_name} onChange={(e) => setField('full_name', e.target.value)} aria-invalid={Boolean(errors.full_name)} />{errors.full_name && <small>{errors.full_name}</small>}</label>
        <label className="field"><span>Phone number <b>*</b></span><input type="tel" autoComplete="tel" inputMode="tel" placeholder="10 digit number" value={form.phone} onChange={(e) => setField('phone', e.target.value)} aria-invalid={Boolean(errors.phone)} />{errors.phone && <small>{errors.phone}</small>}</label>
        <label className="field field-wide"><span>Email <em>Optional</em></span><input type="email" autoComplete="email" value={form.email} onChange={(e) => setField('email', e.target.value)} aria-invalid={Boolean(errors.email)} />{errors.email && <small>{errors.email}</small>}</label>
      </div></section>

      <section className="form-section"><div className="form-section-title"><span>02</span><h2>Choose a car</h2></div>
        {carsLoading && <p className="form-message" role="status">Loading the vehicle catalogue…</p>}
        {carsError && <p className="form-message form-message-error" role="alert">{carsErrorMessage}</p>}
        {!carsLoading && !carsError && cars.length === 0 && <p className="form-message">The catalogue has no vehicles to select right now.</p>}
        <label className="field field-wide"><span>Vehicle <b>*</b></span><select value={form.car_slug} onChange={(e) => setField('car_slug', e.target.value)} disabled={carsLoading || cars.length === 0} aria-invalid={Boolean(errors.car_slug)}><option value="">Select a vehicle</option>{cars.map((car) => <option value={car.slug} key={car.slug}>{getCarName(car)}</option>)}</select>{errors.car_slug && <small>{errors.car_slug}</small>}</label>
        {selectedCar?.rental_price_per_day && <p className="selected-car-price">Listed rate: ₹{Number(selectedCar.rental_price_per_day).toLocaleString('en-IN')} per day. Final terms are confirmed by the team.</p>}
      </section>

      <section className="form-section"><div className="form-section-title"><span>03</span><h2>Pickup and return</h2></div><div className="form-grid">
        <label className="field"><span>Pickup date <b>*</b></span><input type="date" min={today} value={form.pickup_date} onChange={(e) => setField('pickup_date', e.target.value)} aria-invalid={Boolean(errors.pickup_date)} />{errors.pickup_date && <small>{errors.pickup_date}</small>}</label>
        <label className="field"><span>Pickup time (IST) <b>*</b></span><input type="time" value={form.pickup_time} onChange={(e) => setField('pickup_time', e.target.value)} aria-invalid={Boolean(errors.pickup_time)} />{errors.pickup_time && <small>{errors.pickup_time}</small>}</label>
        <label className="field"><span>Return date <b>*</b></span><input type="date" min={form.pickup_date || today} value={form.return_date} onChange={(e) => setField('return_date', e.target.value)} aria-invalid={Boolean(errors.return_date)} />{errors.return_date && <small>{errors.return_date}</small>}</label>
        <label className="field"><span>Return time (IST) <b>*</b></span><input type="time" value={form.return_time} onChange={(e) => setField('return_time', e.target.value)} aria-invalid={Boolean(errors.return_time)} />{errors.return_time && <small>{errors.return_time}</small>}</label>
        <label className="field field-wide"><span>Pickup location <b>*</b></span><input autoComplete="street-address" placeholder="Area or pickup point" value={form.pickup_location} onChange={(e) => setField('pickup_location', e.target.value)} aria-invalid={Boolean(errors.pickup_location)} />{errors.pickup_location && <small>{errors.pickup_location}</small>}</label>
        <label className="field check-field field-wide"><input type="checkbox" checked={differentReturnLocation} onChange={(e) => setDifferentReturnLocation(e.target.checked)} /><span>My return location is different</span></label>
        {differentReturnLocation && <label className="field field-wide"><span>Return location <b>*</b></span><input placeholder="Area or return point" value={form.return_location} onChange={(e) => setField('return_location', e.target.value)} aria-invalid={Boolean(errors.return_location)} />{errors.return_location && <small>{errors.return_location}</small>}</label>}
      </div>
        <div className="method-grid"><fieldset className="method-choice"><legend>Pickup method <b>*</b></legend><label><input type="radio" name="pickup_method" value="customer" checked={form.pickup_method === 'customer'} onChange={(e) => setField('pickup_method', e.target.value)} /><span><strong>I’ll collect the car</strong><small>Pick it up at the agreed location.</small></span></label><label><input type="radio" name="pickup_method" value="staff" checked={form.pickup_method === 'staff'} onChange={(e) => setField('pickup_method', e.target.value)} /><span><strong>Ask about delivery</strong><small>The team can confirm delivery options.</small></span></label></fieldset>
          <fieldset className="method-choice"><legend>Return method <b>*</b></legend><label><input type="radio" name="return_method" value="customer" checked={form.return_method === 'customer'} onChange={(e) => setField('return_method', e.target.value)} /><span><strong>I’ll return the car</strong><small>Return it at the agreed location.</small></span></label><label><input type="radio" name="return_method" value="staff" checked={form.return_method === 'staff'} onChange={(e) => setField('return_method', e.target.value)} /><span><strong>Ask about collection</strong><small>The team can confirm collection options.</small></span></label></fieldset></div>
      </section>

      <section className="form-section"><div className="form-section-title"><span>04</span><h2>Anything else?</h2></div><label className="field field-wide"><span>Message <em>Optional</em></span><textarea rows="4" maxLength="2000" value={form.message} onChange={(e) => setField('message', e.target.value)} placeholder="Share any details that may help us plan." aria-invalid={Boolean(errors.message)} />{errors.message && <small>{errors.message}</small>}<small className="field-hint">{form.message.length} / 2,000 characters</small></label></section>

      {apiError && <p className="form-submit-error" role="alert">{apiError}</p>}
      <div className="submit-row"><p>By sending this enquiry, you’re asking the team to contact you about these rental dates. No account is needed.</p><button className="button button-primary" type="submit" disabled={submitting || carsLoading || Boolean(carsError) || cars.length === 0}>{submitting ? 'Sending…' : 'Send enquiry'} {!submitting && <ArrowRight size={16} />}</button></div>
    </form>
  </main>
}

export default EnquiryPage
