import { Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

function RequireStaff({ children, allowedRoles = ['owner', 'admin_staff'] }) {
  const { user, loading } = useAuth()
  if (loading) return <main className="admin-loading" role="status">Checking your staff session…</main>
  if (!user) return <Navigate to="/admin/login" replace />
  if (!allowedRoles.includes(user.role)) return <main className="admin-loading"><h1>Access is restricted.</h1><p>Your staff role does not include this part of operations.</p></main>
  return children
}

export default RequireStaff
