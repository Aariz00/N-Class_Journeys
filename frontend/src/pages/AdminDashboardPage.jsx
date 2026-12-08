import { useEffect, useState } from 'react'
import { Activity, CalendarClock, CarFront, CheckCheck, ChevronRight, CircleAlert, Clock3, LogOut, RotateCcw, Settings2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { api } from '../lib/api.js'

const metricCards = [
  { key: 'total_vehicles', label: 'Total vehicles', icon: CarFront },
  { key: 'available_vehicles', label: 'Available', icon: CheckCheck },
  { key: 'rented_vehicles', label: 'Currently rented', icon: CalendarClock },
  { key: 'maintenance_vehicles', label: 'Maintenance', icon: Settings2 },
  { key: 'pending_enquiries', label: 'Pending enquiries', icon: CircleAlert },
  { key: 'confirmed_rentals', label: 'Confirmed rentals', icon: CalendarClock },
  { key: 'active_rentals', label: 'Active rentals', icon: Clock3 },
  { key: 'completed_rentals', label: 'Completed rentals', icon: RotateCcw },
]

function istDate(value) {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: true }).format(new Date(value))
}

function StatusBadge({ status }) {
  const label = (status || 'pending').replaceAll('_', ' ')
  return <span className={`admin-status admin-status-${status || 'pending'}`}>{label}</span>
}

function EmptyRows({ children = 'Nothing to show yet.' }) { return <p className="admin-empty">{children}</p> }

function AdminDashboardPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    api.get('/dashboard/summary', { signal: controller.signal }).then(({ data: response }) => setData(response.data)).catch((loadError) => {
      if (loadError.name !== 'CanceledError' && loadError.name !== 'AbortError') setError(loadError.response?.data?.error?.message || 'Could not load the business dashboard.')
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [])

  const signOut = async () => {
    try { await logout() } finally { navigate('/admin/login', { replace: true }) }
  }

  const metrics = data?.metrics || {}
  return <main className="admin-app">
    <aside className="admin-sidebar">
      <Link className="admin-brand" to="/"><span className="mark">N</span><span>N — CLASS<br />JOURNEYS</span></Link>
      <nav className="admin-side-section"><small>OPERATIONS</small><span className="admin-side-active"><Activity size={16} /> Overview</span><Link to="/admin/vehicles">Vehicles</Link><Link to="/admin/enquiries">Enquiries</Link><Link to="/admin/customers">Customers</Link><Link to="/admin/rentals">Rental history</Link><Link to="/admin/operations">Handover & returns</Link><Link to="/admin/reports">Reports</Link>{user?.role === 'owner' && <Link to="/admin/staff">Staff</Link>}</nav>
      <Link className="admin-side-back" to="/"><ArrowLeftIcon /> Public website</Link>
      <div className="admin-user"><span className="admin-avatar">{user?.name?.slice(0, 1)?.toUpperCase() || 'N'}</span><span><strong>{user?.name}</strong><small>{user?.role === 'owner' ? 'Owner' : 'Admin staff'}</small></span><button aria-label="Sign out" onClick={signOut}><LogOut size={16} /></button></div>
    </aside>
    <section className="admin-main">
      <div className="admin-topline"><div><p className="eyebrow">BUSINESS OVERVIEW · JABALPUR</p><h1>Good day, {user?.name?.split(' ')[0]}.</h1></div><button className="admin-logout-mobile" onClick={signOut}><LogOut size={15} /> Sign out</button></div>
      {loading && <p className="admin-loading-inline" role="status">Loading business activity…</p>}
      {error && <p className="admin-error-banner" role="alert">{error}</p>}
      {!loading && !error && data && <>
        <div className="metric-grid">{metricCards.map(({ key, label, icon: Icon }) => <article className="metric-card" key={key}><span className="metric-icon"><Icon size={16} /></span><span className="metric-label">{label}</span><strong>{metrics[key] ?? 0}</strong></article>)}</div>
        <div className="admin-panels-grid">
          <section className="admin-panel admin-panel-wide"><div className="admin-panel-heading"><div><p className="eyebrow">LATEST REQUESTS</p><h2>Recent enquiries</h2></div><span className="panel-count">{data.recent_enquiries.length}</span></div>
            {data.recent_enquiries.length ? <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Customer</th><th>Vehicle</th><th>Pickup</th><th>Status</th></tr></thead><tbody>{data.recent_enquiries.map((item) => <tr key={`${item.customer_name}-${item.created_at}`}><td>{item.customer_name}</td><td>{item.vehicle_name}</td><td>{istDate(item.pickup_at)}</td><td><StatusBadge status={item.status} /></td></tr>)}</tbody></table></div> : <EmptyRows>No enquiries have been received yet.</EmptyRows>}
          </section>
          <section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">NEXT ON THE CALENDAR</p><h2>Upcoming pickups</h2></div><CalendarClock size={17} /></div>
            {data.upcoming_pickups.length ? <div className="admin-record-list">{data.upcoming_pickups.map((item) => <div className="admin-record" key={item.reference}><span className="record-date">{istDate(item.scheduled_pickup_at)}</span><strong>{item.vehicle_name}</strong><small>{item.customer_name}</small></div>)}</div> : <EmptyRows>No pickups are scheduled.</EmptyRows>}
          </section>
          <section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">VEHICLES OUT</p><h2>Upcoming returns</h2></div><RotateCcw size={17} /></div>
            {data.upcoming_returns.length ? <div className="admin-record-list">{data.upcoming_returns.map((item) => <div className="admin-record" key={item.reference}><span className="record-date">{istDate(item.scheduled_return_at)}</span><strong>{item.vehicle_name}</strong><small>{item.customer_name}</small></div>)}</div> : <EmptyRows>No returns are scheduled.</EmptyRows>}
          </section>
          <section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">RECENTLY CLOSED</p><h2>Completed rentals</h2></div><CheckCheck size={17} /></div>
            {data.recently_completed.length ? <div className="admin-record-list">{data.recently_completed.map((item) => <div className="admin-record" key={item.reference}><span className="record-date">{istDate(item.scheduled_return_at)}</span><strong>{item.vehicle_name}</strong><small>{item.customer_name}</small></div>)}</div> : <EmptyRows>No completed rentals yet.</EmptyRows>}
          </section>
          <section className="admin-panel"><div className="admin-panel-heading"><div><p className="eyebrow">TEAM ACTIVITY</p><h2>Recent activity</h2></div><Activity size={17} /></div>
            {data.recent_activity.length ? <div className="admin-record-list">{data.recent_activity.map((item, index) => <div className="admin-activity" key={`${item.action}-${index}`}><strong>{item.action.replaceAll('_', ' ')}</strong><span>{item.staff_name || 'Staff account'} · {istDate(item.created_at)}</span></div>)}</div> : <EmptyRows>Staff activity will appear here.</EmptyRows>}
          </section>
        </div>
      </>}
      <footer className="admin-footer"><span>N — CLASS JOURNEYS</span><span>Operations dashboard <ChevronRight size={13} /></span></footer>
    </section>
  </main>
}

function ArrowLeftIcon() { return <span aria-hidden="true">←</span> }

export default AdminDashboardPage
