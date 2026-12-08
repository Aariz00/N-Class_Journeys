import { useCallback, useEffect, useMemo, useState } from 'react'
import { ArrowDownToLine, CalendarClock, ChevronRight, LogOut } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { api } from '../lib/api.js'

const zero = { total_rentals: 0, active_rentals: 0, completed_rentals: 0, cancelled_rentals: 0, vehicle_history: [], staff_activity: [], rental_rows: [] }
function AdminReportsPage() {
  const { user, logout } = useAuth()
  const [filters, setFilters] = useState({ date_from: '', date_to: '', status: '', car_slug: '', customer_id: '', staff_id: '', q: '' })
  const [cars, setCars] = useState([])
  const [customers, setCustomers] = useState([])
  const [staff, setStaff] = useState([])
  const [data, setData] = useState(zero)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [downloading, setDownloading] = useState(false)
  const query = useMemo(() => Object.fromEntries(Object.entries(filters).filter(([, value]) => value)), [filters])
  const refresh = useCallback(async () => {
    setLoading(true); setError('')
    try { const response = await api.get('/reports/summary', { params: query }); setData(response.data.data) }
    catch (e) { setError(e.response?.data?.error?.message || 'Reports could not be loaded.') }
    finally { setLoading(false) }
  }, [query])
  useEffect(() => { Promise.all([api.get('/admin/cars', { params: { per_page: 100 } }), api.get('/admin/customers', { params: { per_page: 100 } }), api.get('/admin/staff')]).then(([carResult, customerResult, staffResult]) => { setCars(carResult.data.data); setCustomers(customerResult.data.data); setStaff(staffResult.data.data.filter((person) => person.is_active)) }).catch(() => {}) }, [])
  useEffect(() => { refresh() }, [refresh])
  const set = (key, value) => setFilters((current) => ({ ...current, [key]: value }))
  const download = async () => {
    setDownloading(true); setError('')
    try { const response = await api.get('/reports/rentals.csv', { params: query, responseType: 'blob' }); const url = URL.createObjectURL(response.data); const a = document.createElement('a'); a.href = url; a.download = 'nclass-rental-report.csv'; a.click(); URL.revokeObjectURL(url) }
    catch (e) { setError(e.response?.data?.error?.message || 'CSV export could not be created.') }
    finally { setDownloading(false) }
  }
  return <main className="admin-app"><aside className="admin-sidebar"><Link className="admin-brand" to="/"><span className="mark">N</span><span>N — CLASS<br />JOURNEYS</span></Link><nav className="admin-side-section"><small>OPERATIONS</small><Link to="/admin"><CalendarClock size={15} />Overview</Link><Link to="/admin/vehicles">Vehicles</Link><Link to="/admin/enquiries">Enquiries</Link><Link to="/admin/customers">Customers</Link><Link to="/admin/rentals">Rental history</Link><Link to="/admin/operations">Handover & returns</Link><Link className="active" to="/admin/reports">Reports</Link>{user?.role === 'owner' && <Link to="/admin/staff">Staff</Link>}</nav><div className="admin-user"><span className="admin-avatar">{user?.name?.slice(0,1)?.toUpperCase() || 'N'}</span><span><strong>{user?.name}</strong><small>{user?.role?.replaceAll('_',' ')}</small></span><button aria-label="Sign out" onClick={logout}><LogOut size={15} /></button></div></aside>
    <section className="admin-main"><div className="admin-topline"><div><p className="eyebrow">BUSINESS OVERVIEW · JABALPUR</p><h1>Reports</h1></div><button className="button button-primary" onClick={download} disabled={downloading}><ArrowDownToLine size={15} />{downloading ? 'Preparing…' : 'Export CSV'}</button></div>
      <div className="report-filters"><label>From<input type="date" value={filters.date_from} onChange={(e) => set('date_from',e.target.value)} /></label><label>To<input type="date" value={filters.date_to} onChange={(e) => set('date_to',e.target.value)} /></label><label>Vehicle<select value={filters.car_slug} onChange={(e) => set('car_slug',e.target.value)}><option value="">All vehicles</option>{cars.map((car) => <option key={car.id} value={car.slug}>{car.name}</option>)}</select></label><label>Status<select value={filters.status} onChange={(e) => set('status',e.target.value)}><option value="">All statuses</option>{['confirmed','active','completed','cancelled'].map((s) => <option key={s} value={s}>{s}</option>)}</select></label><label>Customer<select value={filters.customer_id} onChange={(e) => set('customer_id',e.target.value)}><option value="">All customers</option>{customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.full_name}</option>)}</select></label><label>Staff member<select value={filters.staff_id} onChange={(e) => set('staff_id',e.target.value)}><option value="">All staff</option>{staff.map((person) => <option key={person.id} value={person.id}>{person.name} · {person.role.replaceAll('_',' ')}</option>)}</select></label><label className="report-search">Search<input placeholder="Customer, reference or vehicle" value={filters.q} onChange={(e) => set('q',e.target.value)} /></label></div>
      {error && <p className="admin-error-banner" role="alert">{error}</p>}{loading ? <p className="admin-empty">Loading reports…</p> : <><div className="metric-grid report-metrics">{[['Total rentals',data.total_rentals],['Active',data.active_rentals],['Completed',data.completed_rentals],['Cancelled',data.cancelled_rentals]].map(([name,value]) => <article className="metric-card" key={name}><span>{name}</span><strong>{value}</strong></article>)}</div><div className="operations-columns report-lower"><section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">VEHICLE RENTAL HISTORY</p><h2>Rentals by vehicle</h2></div></div>{data.vehicle_history.map((item) => <div className="report-row" key={item.vehicle}><span>{item.vehicle}</span><strong>{item.rental_count} rentals</strong></div>)}</section><section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">STAFF ACTIVITY</p><h2>Handovers & returns</h2></div></div>{data.staff_activity.length ? data.staff_activity.map((item,index) => <div className="report-row" key={`${item.staff}-${item.action}-${index}`}><span>{item.staff} · {item.action.replaceAll('_',' ')}</span><strong>{item.count}</strong></div>) : <p className="admin-empty">No handover or return activity recorded.</p>}</section></div><section className="admin-panel report-preview"><div className="admin-panel-heading"><div><p className="eyebrow">FILTERED RENTALS · UP TO 500</p><h2>Export preview</h2></div><span className="panel-count">CSV includes up to 10,000 records</span></div><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Reference</th><th>Customer</th><th>Vehicle</th><th>Pickup</th><th>Return</th><th>Status</th><th>Daily price</th><th>Pickup staff</th><th>Return staff</th></tr></thead><tbody>{data.rental_rows.map((r) => <tr key={r.reference}><td>{r.reference}</td><td>{r.customer}</td><td>{r.vehicle}</td><td>{new Date(r.pickup_at).toLocaleDateString('en-IN',{timeZone:'Asia/Kolkata'})}</td><td>{new Date(r.return_at).toLocaleDateString('en-IN',{timeZone:'Asia/Kolkata'})}</td><td>{r.status}</td><td>₹{Number(r.daily_price).toLocaleString('en-IN')}</td><td>{r.pickup_staff || '—'}</td><td>{r.return_staff || '—'}</td></tr>)}</tbody></table></div></section></>}
      <footer className="admin-footer"><span>N — CLASS JOURNEYS</span><span>Asia/Kolkata · IST <ChevronRight size={13} /></span></footer></section></main>
}
export default AdminReportsPage
