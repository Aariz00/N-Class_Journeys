import { useState } from 'react'
import { ArrowLeft, ArrowRight, LockKeyhole } from 'lucide-react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

function AdminLoginPage() {
  const { login, user, loading } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  if (!loading && user) return <Navigate to="/admin" replace />

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate('/admin', { replace: true })
    } catch (loginError) {
      setError(loginError.response?.data?.error?.message || 'Unable to sign in. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return <main className="admin-login-page">
    <section className="admin-login-card">
      <Link className="admin-back-link" to="/"><ArrowLeft size={15} /> Back to the website</Link>
      <div className="admin-lock"><LockKeyhole size={19} /></div>
      <p className="eyebrow">N — CLASS JOURNEYS · STAFF</p>
      <h1>Welcome<br /><em>back.</em></h1>
      <p className="admin-login-copy">Sign in with your staff account to view business operations.</p>
      <form onSubmit={submit} className="admin-login-form">
        <label className="field"><span>Email address</span><input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="field"><span>Password</span><input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {error && <p className="admin-form-error" role="alert">{error}</p>}
        <button className="button button-primary" type="submit" disabled={submitting || loading}>{submitting ? 'Signing in…' : 'Sign in'} {!submitting && <ArrowRight size={16} />}</button>
      </form>
      <p className="admin-login-note">Staff accounts are provisioned by an authorized administrator.</p>
    </section>
    <div className="admin-login-image" role="img" aria-label="N-Class Journeys editorial vehicle photography" />
  </main>
}

export default AdminLoginPage
