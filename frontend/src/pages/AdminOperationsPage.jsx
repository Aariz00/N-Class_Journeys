import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, Check, ChevronRight, Clock3, LogOut, MapPin, RotateCcw, Truck } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { api } from '../lib/api.js'

function istNowInputs() {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date())
  const fields = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  return { date: `${fields.year}-${fields.month}-${fields.day}`, time: `${fields.hour}:${fields.minute}` }
}

function istIso(date, time) { return new Date(`${date}T${time}:00+05:30`).toISOString() }
function displayDate(value) { return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) }

function RecordModal({ rental, event, onClose, onSaved }) {
  const initial = istNowInputs()
  const [form, setForm] = useState({ date: initial.date, time: initial.time, location: rental.location || '', method: rental.method || 'customer', condition: '', odometer: '', fuel: '', notes: '', damage: '' })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [photoFiles, setPhotoFiles] = useState([])
  const pickup = event === 'pickup'
  const prefix = pickup ? 'pickup' : 'return'
  const set = (field, value) => setForm((state) => ({ ...state, [field]: value }))

  const submit = async (e) => {
    e.preventDefault(); setSaving(true); setError('')
    const payload = {
      [`actual_${prefix}_at`]: istIso(form.date, form.time),
      [`${prefix}_location`]: form.location,
      [`${prefix}_method`]: form.method,
      vehicle_condition: form.condition || undefined,
      odometer_reading: form.odometer ? Number(form.odometer) : undefined,
      fuel_level: form.fuel || undefined,
      internal_notes: form.notes || undefined,
    }
    if (!pickup && form.damage) payload.damage_notes = form.damage
    try {
      await api.post(`/operations/rentals/${rental.rental_id}/${prefix}`, payload)
      for (const file of photoFiles) { const form = new FormData(); form.append('record_type', prefix); form.append('file', file); await api.post(`/operations/rentals/${rental.rental_id}/photos`, form) }
      onSaved()
    }
    catch (saveError) { setError(saveError.response?.data?.error?.message || 'The handover record could not be saved.') }
    finally { setSaving(false) }
  }

  return <div className="admin-modal-backdrop"><section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="handover-title"><div className="admin-modal-head"><div><p className="eyebrow">{rental.reference} · {pickup ? 'VEHICLE HANDOVER' : 'VEHICLE RETURN'}</p><h2 id="handover-title">{rental.vehicle_name}</h2></div><button type="button" className="admin-icon-button" onClick={onClose} aria-label="Close">×</button></div>
    <div className="operation-customer"><strong>{rental.customer_name}</strong><a href={`tel:${rental.customer_phone}`}>{rental.customer_phone}</a><span>{displayDate(rental.scheduled_at)} scheduled</span></div>
    <form className="vehicle-editor-form" onSubmit={submit}><div className="form-grid"><label className="field"><span>Actual {pickup ? 'pickup' : 'return'} date (IST) <b>*</b></span><input type="date" required value={form.date} onChange={(e) => set('date', e.target.value)} /></label><label className="field"><span>Actual time (IST) <b>*</b></span><input type="time" required value={form.time} onChange={(e) => set('time', e.target.value)} /></label><label className="field field-wide"><span>{pickup ? 'Pickup' : 'Return'} location <b>*</b></span><input required value={form.location} onChange={(e) => set('location', e.target.value)} /></label><label className="field field-wide"><span>{pickup ? 'Handover' : 'Received'} method <b>*</b></span><select value={form.method} onChange={(e) => set('method', e.target.value)}><option value="customer">Customer {pickup ? 'collects' : 'returns'}</option><option value="staff">Staff {pickup ? 'delivers' : 'collects'}</option></select></label><label className="field field-wide"><span>Vehicle condition</span><textarea rows="2" value={form.condition} onChange={(e) => set('condition', e.target.value)} /></label><label className="field"><span>Odometer reading</span><input type="number" min="0" value={form.odometer} onChange={(e) => set('odometer', e.target.value)} /></label><label className="field"><span>Fuel level</span><input value={form.fuel} onChange={(e) => set('fuel', e.target.value)} placeholder="As recorded" /></label><label className="field field-wide"><span>Condition photos · JPEG, PNG or WebP · max 8 MB each</span><input type="file" multiple accept="image/jpeg,image/png,image/webp" onChange={(e) => setPhotoFiles(Array.from(e.target.files || []))} /></label>{!pickup && <label className="field field-wide"><span>Damage or issues</span><textarea rows="2" value={form.damage} onChange={(e) => set('damage', e.target.value)} /></label>}<label className="field field-wide"><span>Internal notes</span><textarea rows="2" value={form.notes} onChange={(e) => set('notes', e.target.value)} /></label></div>
      {error && <p className="admin-form-error" role="alert">{error}</p>}<div className="admin-modal-actions"><button type="button" className="admin-secondary-button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : pickup ? 'Record handover' : 'Record return'} <Check size={15} /></button></div>
    </form>
  </section></div>
}

function AdminOperationsPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [queue, setQueue] = useState({ pickups: [], returns: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [active, setActive] = useState(null)

  const refresh = useCallback(async () => {
    setLoading(true); setError('')
    try { const { data } = await api.get('/operations/queue'); setQueue(data.data) }
    catch (loadError) { setError(loadError.response?.data?.error?.message || 'The operations schedule could not load.') }
    finally { setLoading(false) }
  }, [])
  useEffect(() => { refresh() }, [refresh])
  const signOut = async () => { try { await logout() } finally { navigate('/admin/login', { replace: true }) } }
  const saved = async () => { setActive(null); setNotice('Rental record updated.'); await refresh() }

  const renderQueue = (items, event) => items.length ? <div className="operations-list">{items.map((item) => <article className="operations-card" key={item.rental_id}><div className="operations-card-top"><span className="operation-date">{displayDate(item.scheduled_at)} IST</span><span className="operation-ref">{item.reference}</span></div><h3>{item.vehicle_name}</h3><p className="operation-customer-name">{item.customer_name}</p><div className="operation-details"><span><Clock3 size={13} />{event === 'pickup' ? 'Pickup' : 'Return'} · {item.method === 'staff' ? 'Staff' : 'Customer'}</span><span><MapPin size={13} />{item.location || 'Location to confirm'}</span></div><div className="operation-contact"><a href={`tel:${item.customer_phone}`}>{item.customer_phone}</a><button className="button button-primary" onClick={() => setActive({ rental: item, event })}>{event === 'pickup' ? <Truck size={15} /> : <RotateCcw size={15} />}{event === 'pickup' ? 'Record handover' : 'Record return'}</button></div></article>)}</div> : <p className="admin-empty">No {event === 'pickup' ? 'confirmed pickups' : 'open returns'} in the operations queue.</p>

  return <main className="admin-app"><aside className="admin-sidebar"><Link className="admin-brand" to="/"><span className="mark">N</span><span>N — CLASS<br />JOURNEYS</span></Link><nav className="admin-side-section"><small>OPERATIONS</small>{user?.role !== 'operations_staff' && <Link to="/admin"><Clock3 size={15} />Overview</Link>}{user?.role !== 'operations_staff' && <><Link to="/admin/vehicles">Vehicles</Link><Link to="/admin/enquiries">Enquiries</Link><Link to="/admin/customers">Customers</Link><Link to="/admin/rentals">Rental history</Link><Link to="/admin/reports">Reports</Link></>}</nav><div className="admin-user"><span className="admin-avatar">{user?.name?.slice(0,1)?.toUpperCase() || 'N'}</span><span><strong>{user?.name}</strong><small>{user?.role?.replaceAll('_',' ')}</small></span><button onClick={signOut} aria-label="Sign out"><LogOut size={15} /></button></div></aside>
    <section className="admin-main"><div className="admin-topline"><div><p className="eyebrow">HANDOVERS & RETURNS · JABALPUR</p><h1>Operations queue</h1></div><Link className="admin-back-link" to="/"><ArrowLeft size={14} /> Public site</Link></div>
      <p className="operations-intro">Record each vehicle handover and return here. A rental becomes active only after handover is saved.</p>
      {notice && <p className="admin-success-banner" role="status">{notice}</p>}{error && <p className="admin-error-banner" role="alert">{error}</p>}{loading && <p className="admin-empty" role="status">Loading operations…</p>}
      {!loading && !error && <div className="operations-columns"><section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">CONFIRMED RENTALS</p><h2>Pickups to record</h2></div><Truck size={17} /></div>{renderQueue(queue.pickups,'pickup')}</section><section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">ACTIVE RENTALS</p><h2>Returns to record</h2></div><RotateCcw size={17} /></div>{renderQueue(queue.returns,'return')}</section></div>}
      <footer className="admin-footer"><span>N — CLASS JOURNEYS</span><span>Asia/Kolkata · IST <ChevronRight size={13} /></span></footer>
    </section>{active && <RecordModal rental={active.rental} event={active.event} onClose={() => setActive(null)} onSaved={saved} />}
  </main>
}

export default AdminOperationsPage
