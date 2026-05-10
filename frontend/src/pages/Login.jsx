import { useState } from 'react'
import { useNavigate, Navigate } from 'react-router-dom'
import axios from 'axios'
import { Mail, Lock, UserPlus, LogIn, ShieldCheck, AlertCircle, Eye, EyeOff, Activity } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext.jsx'
import { API_BASE } from '../lib/api.js'

function InputWithIcon({ icon: Icon, type, id, placeholder, value, onChange, required, minLength, children }) {
  const [show, setShow] = useState(false)
  const isPassword = type === 'password'
  return (
    <div className="input-icon-wrap">
      <Icon size={15} className="input-icon-left" />
      <input
        id={id}
        type={isPassword ? (show ? 'text' : 'password') : type}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        required={required}
        minLength={minLength}
        style={{ paddingLeft: 38, paddingRight: isPassword ? 40 : undefined }}
      />
      {isPassword && (
        <button type="button" className="input-icon-right" onClick={() => setShow(s => !s)} tabIndex={-1}>
          {show ? <EyeOff size={15} /> : <Eye size={15} />}
        </button>
      )}
    </div>
  )
}

export default function Login() {
  const { login, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const [tab, setTab] = useState('login')

  const [lEmail, setLEmail] = useState('')
  const [lPass,  setLPass]  = useState('')
  const [rName,  setRName]  = useState('')
  const [rEmail, setREmail] = useState('')
  const [rPass,  setRPass]  = useState('')
  const [rAge,   setRAge]   = useState('')
  const [rSex,   setRSex]   = useState('')

  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')

  if (isAuthenticated) return <Navigate to="/" replace />

  async function handleLogin(e) {
    e.preventDefault()
    setError(''); setLoading(true)
    try {
      const { data } = await axios.post(`${API_BASE}/api/auth/login`, {
        email: lEmail.trim().toLowerCase(), password: lPass,
      })
      login(data.user, data.token)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Check your credentials.')
    } finally { setLoading(false) }
  }

  async function handleRegister(e) {
    e.preventDefault()
    setError(''); setLoading(true)
    try {
      const { data } = await axios.post(`${API_BASE}/api/auth/register`, {
        name: rName.trim(), email: rEmail.trim().toLowerCase(), password: rPass,
        age: rAge ? parseInt(rAge) : null, sex: rSex || null,
      })
      login(data.user, data.token)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.')
    } finally { setLoading(false) }
  }

  return (
    <div className="login-page">
      <div className="login-blob login-blob-1" />
      <div className="login-blob login-blob-2" />
      <div className="login-blob login-blob-3" />

      <div className="login-card">
        {/* Logo */}
        <div className="login-logo">
          <div className="login-logo-icon-wrap">
            <Activity size={28} color="#fff" strokeWidth={2.5} />
          </div>
          <div className="login-logo-name">IntelliBlood</div>
          <div className="login-logo-sub">AI-Powered Blood Test Analysis</div>
        </div>

        {/* Tabs */}
        <div className="login-tabs">
          <button className={`login-tab ${tab==='login'    ? 'active':''}`} onClick={() => { setTab('login');    setError('') }} id="tab-login">Sign In</button>
          <button className={`login-tab ${tab==='register' ? 'active':''}`} onClick={() => { setTab('register'); setError('') }} id="tab-register">Create Account</button>
        </div>

        {/* Error */}
        {error && (
          <div className="alert alert-error" style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
            <AlertCircle size={16} style={{ flexShrink: 0 }} /> {error}
          </div>
        )}

        {/* Login Form */}
        {tab === 'login' && (
          <form onSubmit={handleLogin}>
            <div className="form-group">
              <label htmlFor="l-email">Email</label>
              <InputWithIcon icon={Mail} type="email" id="l-email" placeholder="you@example.com"
                value={lEmail} onChange={e => setLEmail(e.target.value)} required />
            </div>
            <div className="form-group">
              <label htmlFor="l-pass">Password</label>
              <InputWithIcon icon={Lock} type="password" id="l-pass" placeholder="Enter your password"
                value={lPass} onChange={e => setLPass(e.target.value)} required />
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading} id="login-submit-btn" style={{ marginTop: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
              {loading ? <span className="btn-spinner" /> : <LogIn size={16} />}
              {loading ? 'Signing in…' : 'Sign In'}
            </button>
          </form>
        )}

        {/* Register Form */}
        {tab === 'register' && (
          <form onSubmit={handleRegister}>
            <div className="form-group">
              <label htmlFor="r-name">Full Name</label>
              <InputWithIcon icon={UserPlus} type="text" id="r-name" placeholder="Kartik Malik"
                value={rName} onChange={e => setRName(e.target.value)} required />
            </div>
            <div className="form-group">
              <label htmlFor="r-email">Email</label>
              <InputWithIcon icon={Mail} type="email" id="r-email" placeholder="you@example.com"
                value={rEmail} onChange={e => setREmail(e.target.value)} required />
            </div>
            <div className="form-group">
              <label htmlFor="r-pass">Password</label>
              <InputWithIcon icon={Lock} type="password" id="r-pass" placeholder="Min. 6 characters"
                value={rPass} onChange={e => setRPass(e.target.value)} required minLength={6} />
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="r-age">Age <span style={{ color: '#475569', fontWeight: 400 }}>(optional)</span></label>
                <input id="r-age" type="number" min="1" max="120" placeholder="e.g. 28"
                  value={rAge} onChange={e => setRAge(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="r-sex">Biological Sex <span style={{ color: '#475569', fontWeight: 400 }}>(optional)</span></label>
                <select id="r-sex" value={rSex} onChange={e => setRSex(e.target.value)}>
                  <option value="">Select…</option>
                  <option>Male</option>
                  <option>Female</option>
                  <option>Other / Prefer not to say</option>
                </select>
              </div>
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading} id="register-submit-btn" style={{ marginTop: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
              {loading ? <span className="btn-spinner" /> : <UserPlus size={16} />}
              {loading ? 'Creating account…' : 'Create Account'}
            </button>
          </form>
        )}

        <div className="login-disclaimer">
          <ShieldCheck size={13} style={{ display: 'inline', marginRight: 4, verticalAlign: 'middle' }} />
          Your data is stored securely. IntelliBlood is for informational purposes only — always consult a qualified healthcare professional.
        </div>
      </div>
    </div>
  )
}
