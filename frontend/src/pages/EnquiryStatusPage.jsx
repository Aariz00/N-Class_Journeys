import { useState } from 'react'
import { ArrowRight, ArrowUpRight, Search } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api.js'

const statusLabels = {
  pending: 'Pending', under_review: 'Under review', approved: 'Approved', rejected: 'Declined', confirmed: 'Confirmed', cancelled: 'Cancelled',
}

function formatDate(value) {
  return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) + ' IST'
}

function EnquiryStatusPage() {
  const [reference, setReference] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const lookup = async (event) => {
    event.preventDefault()
    const token = reference.trim()
    if (!token) { setError('Enter your private enquiry reference.'); return }
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const response = await api.post('/enquiries/status', { reference: token })
      setResult(response.data.data)
    } catch (lookupError) {
      setError(lookupError.response?.status === 404 ? 'We could not find an enquiry with that reference. Check it and try again.' : 'Status is unavailable right now. Please try again shortly.')
    } finally {
      setLoading(false)
    }
  }

  return <main className="status-page page-pad">
    <p className="eyebrow">N — CLASS JOURNEYS</p><h1>Check your<br /><em>enquiry.</em></h1><p className="status-intro">Enter the private reference shown when you sent your enquiry. You don’t need to create an account.</p>
    <form className="status-form" onSubmit={lookup}><label className="field"><span>Enquiry reference</span><input autoComplete="off" spellCheck="false" placeholder="NCJ-…" value={reference} onChange={(e) => { setReference(e.target.value); setError(''); setResult(null) }} /></label><button className="button button-primary" type="submit" disabled={loading}>{loading ? 'Checking…' : 'Check status'} <Search size={15} /></button></form>
    {error && <p className="status-error" role="alert">{error}</p>}
    {result && <section className="status-result" aria-live="polite"><p className="eyebrow">ENQUIRY STATUS</p><span className={`status-badge status-${result.status}`}>{statusLabels[result.status] || 'In progress'}</span><h2>{result.car_name}</h2><dl><div><dt>Pickup</dt><dd>{formatDate(result.pickup_at)}</dd></div><div><dt>Return</dt><dd>{formatDate(result.return_at)}</dd></div></dl><p>This status view contains only your enquiry status and trip dates. For changes, contact the team with your reference.</p><Link className="text-link" to="/contact">Contact the team <ArrowUpRight size={15} /></Link></section>}
    <div className="status-footnote"><span>Can’t find your reference?</span><Link to="/contact">Get in touch <ArrowRight size={14} /></Link></div>
  </main>
}

export default EnquiryStatusPage
