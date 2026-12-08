import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, CalendarClock, Check, ChevronRight, Edit3, Plus, Search, X } from 'lucide-react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { api } from '../lib/api.js'

const paths = {
  vehicles: { endpoint: '/admin/cars', title: 'Vehicles', eyebrow: 'FLEET MANAGEMENT' },
  enquiries: { endpoint: '/admin/enquiries', title: 'Enquiries', eyebrow: 'CUSTOMER REQUESTS' },
  customers: { endpoint: '/admin/customers', title: 'Customers', eyebrow: 'CUSTOMER RECORDS' },
  rentals: { endpoint: '/admin/rentals', title: 'Rental history', eyebrow: 'RENTAL OPERATIONS' },
}

const blankVehicle = { name: '', brand: '', model: '', registration_number: '', category: '', description: '', rental_price_per_day: '', specifications: '{}', main_image_url: '', status: 'inactive', is_featured: false }

function formatDate(value) {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function Badge({ status }) { return <span className={`admin-status admin-status-${status}`}>{(status || '').replaceAll('_', ' ')}</span> }

function VehicleEditor({ initial, onClose, onSaved }) {
  const currentPhoto = initial?.images?.find((image) => image.is_primary) || [...(initial?.images || [])].sort((a, b) => b.position - a.position)[0]
  const [form, setForm] = useState(initial ? { ...initial, main_image_url: currentPhoto?.image_url || initial.main_image_url, rental_price_per_day: initial.rental_price_per_day || '', specifications: JSON.stringify(initial.specifications || {}, null, 2) } : blankVehicle)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [imageFile, setImageFile] = useState(null)
  const [imagePreview, setImagePreview] = useState(currentPhoto?.image_url || initial?.main_image_url || '')
  const [imagePreviewFailed, setImagePreviewFailed] = useState(false)
  const set = (field, value) => setForm((current) => ({ ...current, [field]: value }))

  useEffect(() => {
    setImagePreviewFailed(false)
    if (!imageFile) {
      setImagePreview(form.main_image_url || currentPhoto?.image_url || '')
      return undefined
    }
    const preview = URL.createObjectURL(imageFile)
    setImagePreview(preview)
    return () => URL.revokeObjectURL(preview)
  }, [imageFile, form.main_image_url, currentPhoto?.image_url])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    let specifications
    try { specifications = JSON.parse(form.specifications || '{}') } catch { setError('Specifications must be valid JSON.'); return }
    if (!specifications || Array.isArray(specifications) || typeof specifications !== 'object') { setError('Specifications must be a JSON object.'); return }
    const payload = { ...form, rental_price_per_day: form.rental_price_per_day === '' ? null : form.rental_price_per_day, specifications }
    delete payload.id; delete payload.slug; delete payload.images; delete payload.created_at; delete payload.updated_at
    if (initial?.status === 'rented') delete payload.status
    setSaving(true)
    try {
      const saved = initial ? await api.patch(`/admin/cars/${initial.id}`, payload) : await api.post('/admin/cars', payload)
      const carId = initial?.id || saved.data.data.id
      if (imageFile) {
        const image = new FormData(); image.append('file', imageFile)
        const uploaded = await api.post(`/admin/cars/${carId}/images`, image)
        const uploadedUrl = uploaded.data.data.image_url
        if (uploadedUrl) set('main_image_url', uploadedUrl)
      }
      onSaved()
    } catch (saveError) {
      setError(saveError.response?.data?.error?.message || 'Vehicle could not be saved.')
    } finally { setSaving(false) }
  }

  return <div className="admin-modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="vehicle-editor-title">
    <div className="admin-modal-head"><div><p className="eyebrow">FLEET RECORD</p><h2 id="vehicle-editor-title">{initial ? 'Edit vehicle' : 'Add a vehicle'}</h2></div><button type="button" className="admin-icon-button" aria-label="Close" onClick={onClose}><X size={18} /></button></div>
    <form className="vehicle-editor-form" onSubmit={submit}>
      <div className="form-grid"><label className="field"><span>Display name <b>*</b></span><input required value={form.name} onChange={(e) => set('name', e.target.value)} /></label><label className="field"><span>Brand <b>*</b></span><input required value={form.brand} onChange={(e) => set('brand', e.target.value)} /></label><label className="field"><span>Model <b>*</b></span><input required value={form.model} onChange={(e) => set('model', e.target.value)} /></label><label className="field"><span>Category</span><input value={form.category || ''} onChange={(e) => set('category', e.target.value)} /></label><label className="field"><span>Registration number <em>Private</em></span><input value={form.registration_number || ''} onChange={(e) => set('registration_number', e.target.value)} /></label><label className="field"><span>Rental price per day (₹)</span><input inputMode="decimal" value={form.rental_price_per_day} onChange={(e) => set('rental_price_per_day', e.target.value)} /></label><label className="field"><span>Vehicle status</span><select value={form.status} onChange={(e) => set('status', e.target.value)}><option value="inactive">Inactive</option><option value="available">Available</option><option value="maintenance">Maintenance</option>{initial?.status === 'rented' && <option value="rented" disabled>Rented · change through return</option>}</select></label><label className="field"><span>Main image URL</span><input type="url" value={form.main_image_url || ''} onChange={(e) => set('main_image_url', e.target.value)} /></label><label className="featured-vehicle-field field-wide"><input type="checkbox" checked={Boolean(form.is_featured)} onChange={(e) => set('is_featured', e.target.checked)} /><span><strong>Show on homepage</strong><small>Homepage displays up to three featured cars.</small></span></label><label className="field field-wide"><span>Upload vehicle photo · JPEG, PNG or WebP · max 8 MB</span><input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setImageFile(e.target.files?.[0] || null)} />{imageFile && <small className="vehicle-upload-name">Selected: {imageFile.name} · This upload becomes the main photo when saved.</small>}</label>
        {imagePreview && <div className="vehicle-preview-wrap field-wide"><span className="vehicle-preview-label">{imageFile ? 'New main photo preview' : 'Current main photo'}</span>{!imagePreviewFailed ? <img className="vehicle-image-preview" src={imagePreview} alt="Vehicle photo preview" onError={() => setImagePreviewFailed(true)} /> : <p className="vehicle-preview-error">This image can’t be displayed. Check the image URL or choose a photo to upload.</p>}</div>}
        <label className="field field-wide"><span>Description</span><textarea rows="3" value={form.description || ''} onChange={(e) => set('description', e.target.value)} /></label><label className="field field-wide"><span>Verified specifications (JSON)</span><textarea rows="4" value={form.specifications} onChange={(e) => set('specifications', e.target.value)} /></label></div>
      {error && <p className="admin-form-error" role="alert">{error}</p>}
      <div className="admin-modal-actions"><button type="button" className="admin-secondary-button" onClick={onClose}>Cancel</button><button type="submit" className="button button-primary" disabled={saving}>{saving ? 'Saving…' : 'Save vehicle'} <Check size={15} /></button></div>
    </form>
  </section></div>
}

function EnquiryReview({ enquiry, onClose, onSaved }) {
  const [status, setStatus] = useState(enquiry.status)
  const [notes, setNotes] = useState(enquiry.internal_notes || '')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError('')
    try { await api.patch(`/admin/enquiries/${enquiry.id}`, { status, internal_notes: notes }); onSaved() }
    catch (saveError) { setError(saveError.response?.data?.error?.message || 'Enquiry could not be updated.') }
    finally { setSaving(false) }
  }
  const transitions = {
    pending: [['pending', 'Pending'], ['under_review', 'Under review']],
    under_review: [['under_review', 'Under review'], ['approved', 'Approve'], ['rejected', 'Reject']],
    approved: [['approved', 'Approved'], ['confirmed', 'Confirm rental'], ['rejected', 'Reject'], ['cancelled', 'Cancel']],
    confirmed: [['confirmed', 'Confirmed'], ['cancelled', 'Cancel confirmed rental']],
    rejected: [['rejected', 'Rejected']], cancelled: [['cancelled', 'Cancelled']],
  }
  return <div className="admin-modal-backdrop"><section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="enquiry-review-title"><div className="admin-modal-head"><div><p className="eyebrow">ENQUIRY · {formatDate(enquiry.created_at)}</p><h2 id="enquiry-review-title">{enquiry.customer.full_name}</h2></div><button type="button" className="admin-icon-button" aria-label="Close" onClick={onClose}><X size={18} /></button></div>
    <div className="enquiry-review-facts"><span><b>Vehicle</b>{enquiry.vehicle.name}</span><span><b>Phone</b><a href={`tel:${enquiry.customer.phone}`}>{enquiry.customer.phone}</a></span><span><b>Pickup</b>{formatDate(enquiry.pickup_at)}</span><span><b>Return</b>{formatDate(enquiry.return_at)}</span><span><b>Pickup location</b>{enquiry.pickup_location}</span><span><b>Return method</b>{enquiry.return_method === 'staff' ? 'Staff collection' : 'Customer return'}</span></div>
    {enquiry.message && <p className="enquiry-review-message">“{enquiry.message}”</p>}
    <form className="vehicle-editor-form" onSubmit={submit}><div className="form-grid"><label className="field field-wide"><span>Enquiry status</span><select value={status} onChange={(e) => setStatus(e.target.value)}>{(transitions[enquiry.status] || [[enquiry.status, enquiry.status]]).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label className="field field-wide"><span>Internal notes <em>Private to staff</em></span><textarea rows="4" value={notes} onChange={(e) => setNotes(e.target.value)} /></label></div>{error && <p className="admin-form-error" role="alert">{error}</p>}<div className="admin-modal-actions"><button type="button" className="admin-secondary-button" onClick={onClose}>Close</button><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : 'Save update'} <Check size={15} /></button></div></form>
  </section></div>
}

function AdminRecordsPage() {
  const section = useLocation().pathname.split('/')[2] || 'vehicles'
  const config = paths[section]
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [records, setRecords] = useState([])
  const [meta, setMeta] = useState(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editor, setEditor] = useState(null)
  const [review, setReview] = useState(null)
  const [notice, setNotice] = useState('')

  const refresh = useCallback(async () => {
    if (!config) return
    setLoading(true); setError('')
    try {
      const { data } = await api.get(config.endpoint, { params: { page, per_page: 25, ...(search.trim() ? { q: search.trim() } : {}), ...(statusFilter ? { status: statusFilter } : {}) } })
      setRecords(data.data); setMeta(data.meta || null)
    } catch (loadError) { setError(loadError.response?.data?.error?.message || 'Records could not be loaded.') }
    finally { setLoading(false) }
  }, [config, page, search, statusFilter])

  useEffect(() => { refresh() }, [refresh])

  if (!config) return <main className="admin-loading"><h1>Page not found.</h1><Link to="/admin">Dashboard</Link></main>

  const finishSave = async (message) => { setEditor(null); setReview(null); setNotice(message); await refresh() }
  const updateVehicleStatus = async (vehicle, status) => {
    try { await api.patch(`/admin/cars/${vehicle.id}`, { status }); setNotice('Vehicle status updated.'); await refresh() }
    catch (updateError) { setError(updateError.response?.data?.error?.message || 'Vehicle status could not be changed.') }
  }
  const signOut = async () => { try { await logout() } finally { navigate('/admin/login', { replace: true }) } }

  return <main className="admin-app">
    <aside className="admin-sidebar"><Link className="admin-brand" to="/"><span className="mark">N</span><span>N — CLASS<br />JOURNEYS</span></Link><nav className="admin-side-section" aria-label="Staff dashboard"><small>OPERATIONS</small><NavLink to="/admin" end><ActivityIcon />Overview</NavLink><NavLink to="/admin/vehicles">Vehicles</NavLink><NavLink to="/admin/enquiries">Enquiries</NavLink><NavLink to="/admin/customers">Customers</NavLink><NavLink to="/admin/rentals">Rental history</NavLink><NavLink to="/admin/operations">Handover & returns</NavLink><NavLink to="/admin/reports">Reports</NavLink>{user?.role === 'owner' && <NavLink to="/admin/staff">Staff</NavLink>}</nav><div className="admin-user"><span className="admin-avatar">{user?.name?.slice(0,1)?.toUpperCase() || 'N'}</span><span><strong>{user?.name}</strong><small>{user?.role === 'owner' ? 'Owner' : 'Admin staff'}</small></span><button aria-label="Sign out" onClick={signOut}><ChevronRight size={15} /></button></div></aside>
    <section className="admin-main"><div className="admin-topline"><div><p className="eyebrow">{config.eyebrow} · JABALPUR</p><h1>{config.title}</h1></div>{section === 'vehicles' && <button className="button button-primary" onClick={() => setEditor({ initial: null })}><Plus size={15} /> Add vehicle</button>}</div>
      <div className="records-toolbar"><label className="record-search"><Search size={15} /><input aria-label="Search records" placeholder="Search records" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} /></label>{section !== 'customers' && <select aria-label="Filter by status" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}><option value="">All statuses</option>{(section === 'vehicles' ? [['available','Available'],['rented','Rented'],['maintenance','Maintenance'],['inactive','Inactive']] : section === 'enquiries' ? [['pending','Pending'],['under_review','Under review'],['approved','Approved'],['confirmed','Confirmed'],['rejected','Rejected'],['cancelled','Cancelled']] : [['confirmed','Confirmed'],['active','Active'],['completed','Completed'],['cancelled','Cancelled']]).map(([value,label]) => <option key={value} value={value}>{label}</option>)}</select>}</div>
      {notice && <p className="admin-success-banner" role="status">{notice}<button aria-label="Dismiss" onClick={() => setNotice('')}><X size={14} /></button></p>}{error && <p className="admin-error-banner" role="alert">{error}</p>}
      <section className="admin-panel records-panel"><div className="admin-panel-heading"><div><p className="eyebrow">DATABASE RECORDS</p><h2>{loading ? 'Loading…' : `${meta?.total ?? records.length} record${(meta?.total ?? records.length) === 1 ? '' : 's'}`}</h2></div><span className="panel-count">{section}</span></div>
        {loading ? <p className="admin-empty">Loading records…</p> : records.length === 0 ? <p className="admin-empty">No records match this view.</p> : <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{section === 'vehicles' ? <><th>Vehicle</th><th>Registration · private</th><th>Daily price</th><th>Status</th><th>Actions</th></> : section === 'enquiries' ? <><th>Customer</th><th>Vehicle</th><th>Pickup</th><th>Status</th><th>Action</th></> : section === 'customers' ? <><th>Customer</th><th>Phone</th><th>Email</th><th>Enquiries</th><th>Rentals</th></> : <><th>Reference</th><th>Customer</th><th>Vehicle</th><th>Pickup</th><th>Return</th><th>Status</th><th>Daily price</th><th>Agreed amount</th><th>Pickup staff</th><th>Return staff</th></>}</tr></thead>
          <tbody>{records.map((record) => section === 'vehicles' ? <tr key={record.id}><td><strong>{record.name}</strong><small>{record.category || `${record.brand} · ${record.model}`}</small></td><td>{record.registration_number || '—'}</td><td>{record.rental_price_per_day ? `₹${Number(record.rental_price_per_day).toLocaleString('en-IN')}` : 'Not set'}</td><td><select className="inline-status" aria-label={`Change ${record.name} status`} value={record.status} onChange={(e) => updateVehicleStatus(record, e.target.value)}><option value="available">Available</option><option value="rented" disabled>Rented · operations</option><option value="maintenance">Maintenance</option><option value="inactive">Inactive</option></select></td><td><button className="admin-table-action" onClick={() => setEditor({ initial: record })}><Edit3 size={14} /> Edit</button></td></tr>
            : section === 'enquiries' ? <tr key={record.id}><td><strong>{record.customer.full_name}</strong><small>{record.customer.phone}</small></td><td>{record.vehicle.name}</td><td>{formatDate(record.pickup_at)}</td><td><Badge status={record.status} /></td><td><button className="admin-table-action" onClick={() => setReview(record)}>Review <ArrowUpRight size={14} /></button></td></tr>
            : section === 'customers' ? <tr key={record.id}><td><strong>{record.full_name}</strong><small>Added {formatDate(record.created_at)}</small></td><td><a href={`tel:${record.phone}`}>{record.phone}</a></td><td>{record.email || '—'}</td><td>{record.total_enquiries}</td><td>{record.total_rentals}</td></tr>
            : <tr key={record.id}><td><strong>{record.reference}</strong></td><td>{record.customer.name}</td><td>{record.vehicle.name}</td><td>{formatDate(record.scheduled_pickup_at)}</td><td>{formatDate(record.scheduled_return_at)}</td><td><Badge status={record.status} /></td><td>₹{Number(record.rental_price_per_day).toLocaleString('en-IN')}</td><td>{record.agreed_rental_amount ? `₹${Number(record.agreed_rental_amount).toLocaleString('en-IN')}` : '—'}</td><td>{record.pickup_staff || '—'}</td><td>{record.return_staff || '—'}</td></tr>)}</tbody></table></div>}
      </section>
      <footer className="admin-footer"><span>N — CLASS JOURNEYS</span><div className="records-pagination"><button type="button" aria-label="Previous page" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}><ArrowLeft size={13} /></button><span>Page {meta?.page ?? page} of {meta?.pages ?? 1}</span><button type="button" aria-label="Next page" disabled={page >= (meta?.pages ?? 1)} onClick={() => setPage((current) => current + 1)}><ArrowRight size={13} /></button></div></footer>
    </section>
    {editor && <VehicleEditor initial={editor.initial} onClose={() => setEditor(null)} onSaved={() => finishSave('Vehicle record saved.')} />}
    {review && <EnquiryReview enquiry={review} onClose={() => setReview(null)} onSaved={() => finishSave('Enquiry updated.')} />}
  </main>
}

function ActivityIcon() { return <CalendarClock size={15} /> }

export default AdminRecordsPage
