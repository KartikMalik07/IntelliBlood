import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useState } from 'react'
import { useAuth } from './contexts/AuthContext.jsx'
import Sidebar from './components/Sidebar.jsx'
import DisclaimerModal from './components/DisclaimerModal.jsx'
import Upload      from './pages/Upload.jsx'
import Dashboard   from './pages/Dashboard.jsx'
import History     from './pages/History.jsx'
import Chat        from './pages/Chat.jsx'
import Diet        from './pages/Diet.jsx'
import Trends      from './pages/Trends.jsx'
import Login       from './pages/Login.jsx'
import AdminPanel  from './pages/AdminPanel.jsx'

/** Redirects unauthenticated users to /login */
function ProtectedRoute({ children, adminOnly = false }) {
  const { isAuthenticated, isAdmin } = useAuth()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  if (adminOnly && !isAdmin) return <Navigate to="/" replace />
  return children
}

export default function App() {
  const [disclaimerAccepted, setDisclaimerAccepted] = useState(
    () => sessionStorage.getItem('ib_disclaimer') === 'true'
  )
  const [currentReport, setCurrentReport] = useState(null)
  const { isAuthenticated } = useAuth()

  function acceptDisclaimer() {
    sessionStorage.setItem('ib_disclaimer', 'true')
    setDisclaimerAccepted(true)
  }

  return (
    <BrowserRouter>
      {/* Disclaimer shown once per session (only after login) */}
      {isAuthenticated && !disclaimerAccepted && (
        <DisclaimerModal onAccept={acceptDisclaimer} />
      )}

      <Routes>
        {/* Public */}
        <Route path="/login" element={<Login />} />

        {/* Protected — all other routes */}
        <Route path="/*" element={
          <ProtectedRoute>
            <div className="app-shell">
              <Sidebar currentReport={currentReport} />
              <main className="main-content">
                <Routes>
                  <Route path="/"          element={<Upload setCurrentReport={setCurrentReport} />} />
                  <Route path="/dashboard" element={<Dashboard currentReport={currentReport} setCurrentReport={setCurrentReport} />} />
                  <Route path="/history"   element={<History setCurrentReport={setCurrentReport} />} />
                  <Route path="/chat"      element={<Chat currentReport={currentReport} />} />
                  <Route path="/diet"      element={<Diet currentReport={currentReport} />} />
                  <Route path="/trends"    element={<Trends />} />
                  <Route path="/admin"     element={
                    <ProtectedRoute adminOnly>
                      <AdminPanel />
                    </ProtectedRoute>
                  } />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </main>
            </div>
          </ProtectedRoute>
        } />
      </Routes>
    </BrowserRouter>
  )
}
