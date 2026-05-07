import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useState } from 'react'
import Sidebar from './components/Sidebar.jsx'
import DisclaimerModal from './components/DisclaimerModal.jsx'
import Upload from './pages/Upload.jsx'
import Dashboard from './pages/Dashboard.jsx'
import History from './pages/History.jsx'
import Chat from './pages/Chat.jsx'
import Diet from './pages/Diet.jsx'
import Trends from './pages/Trends.jsx'

export default function App() {
  const [disclaimerAccepted, setDisclaimerAccepted] = useState(
    () => sessionStorage.getItem('ib_disclaimer') === 'true'
  )
  const [currentReport, setCurrentReport] = useState(null)

  function acceptDisclaimer() {
    sessionStorage.setItem('ib_disclaimer', 'true')
    setDisclaimerAccepted(true)
  }

  return (
    <BrowserRouter>
      {!disclaimerAccepted && <DisclaimerModal onAccept={acceptDisclaimer} />}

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
            <Route path="*"          element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}


