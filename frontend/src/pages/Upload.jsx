import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_BASE } from '../lib/api.js'

const STEPS = [
  { step: 1, label: '🔬 Blood Test Analyst' },
  { step: 2, label: '📚 Research Specialist' },
  { step: 3, label: '💡 Health Advisor' },
  { step: 4, label: '⚙️ Parameter Extraction' },
]

export default function Upload({ setCurrentReport }) {
  const navigate = useNavigate()
  const fileRef  = useRef(null)

  const [fileType, setFileType]     = useState('pdf')
  const [file, setFile]             = useState(null)
  const [dragging, setDragging]     = useState(false)
  const [analyzing, setAnalyzing]   = useState(false)
  const [progress, setProgress]     = useState(0)
  const [activeStep, setActiveStep] = useState(0)
  const [error, setError]           = useState('')

  const [name, setName]           = useState('')
  const [age, setAge]             = useState('')
  const [sex, setSex]             = useState('')
  const [symptoms, setSymptoms]   = useState('')
  const [medications, setMedications] = useState('')

  function handleDrop(e) {
    e.preventDefault(); setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) setFile(f)
  }

  async function handleAnalyze() {
    if (!file) return
    setError(''); setAnalyzing(true); setProgress(5); setActiveStep(0)

    const form = new FormData()
    form.append('file', file)
    form.append('file_type', fileType)
    form.append('name', name)
    form.append('age', age)
    form.append('sex', sex)
    form.append('symptoms', symptoms)
    form.append('medications', medications)

    try {
      const resp = await fetch(`${API_BASE}/api/analyze`, { method: 'POST', body: form })
      if (!resp.ok) throw new Error(`Server error ${resp.status}`)
      if (!resp.body) throw new Error('No response stream')

      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buf += decoder.decode(value, { stream: true })
        const lines = buf.split('\n\n')
        buf = lines.pop()

        for (const chunk of lines) {
          const line = chunk.replace(/^data: /, '').trim()
          if (!line) continue
          try {
            const msg = JSON.parse(line)
            if (msg.type === 'progress') {
              setActiveStep(msg.step)
              setProgress(10 + msg.step * 20)
            } else if (msg.type === 'done') {
              setProgress(100)
              setCurrentReport(msg.data)
              setTimeout(() => navigate('/dashboard'), 400)
            } else if (msg.type === 'error') {
              setError(msg.message)
              setAnalyzing(false)
            }
          } catch { /* skip malformed */ }
        }
      }
    } catch (e) {
      setError(e.message)
      setAnalyzing(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">📤 Upload &amp; Analyze</h1>
      <p className="page-subtitle">Upload your blood test report and enter patient context for a personalized AI analysis.</p>

      {/* ── Patient Context ──────────────────────────────────────────────── */}
      <div className="card">
        <div style={{ fontWeight: 700, color: '#63b3ed', marginBottom: 16 }}>👤 Patient Context <span style={{ color: '#475569', fontWeight: 400, fontSize: '0.8rem' }}>(optional but recommended)</span></div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="pt-name">Full Name</label>
            <input id="pt-name" type="text" placeholder="Jane Doe" value={name} onChange={e => setName(e.target.value)} />
          </div>
          <div className="form-group">
            <label htmlFor="pt-age">Age</label>
            <input id="pt-age" type="number" min="1" max="120" placeholder="e.g. 35" value={age} onChange={e => setAge(e.target.value)} />
          </div>
          <div className="form-group">
            <label htmlFor="pt-sex">Biological Sex</label>
            <select id="pt-sex" value={sex} onChange={e => setSex(e.target.value)}>
              <option value="">Select…</option>
              <option>Female</option>
              <option>Male</option>
              <option>Other / Prefer not to say</option>
            </select>
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="pt-symptoms">Current Symptoms</label>
            <textarea id="pt-symptoms" placeholder="e.g. fatigue, dizziness, headaches" value={symptoms} onChange={e => setSymptoms(e.target.value)} />
          </div>
          <div className="form-group">
            <label htmlFor="pt-meds">Medications / Supplements</label>
            <textarea id="pt-meds" placeholder="e.g. Metformin 500mg, Vitamin D3" value={medications} onChange={e => setMedications(e.target.value)} />
          </div>
        </div>
      </div>

      {/* ── File Type Toggle ─────────────────────────────────────────────── */}
      <div className="card">
        <div style={{ fontWeight: 700, color: '#63b3ed', marginBottom: 16 }}>📎 Upload Report</div>

        <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
          {['pdf', 'image'].map(t => (
            <button
              key={t}
              className={`btn ${fileType === t ? 'btn-secondary' : 'btn-ghost'}`}
              onClick={() => { setFileType(t); setFile(null) }}
              id={`file-type-${t}`}
            >
              {t === 'pdf' ? '📄 PDF' : '🖼️ Image (JPG/PNG)'}
            </button>
          ))}
        </div>

        {/* Drop Zone */}
        <div
          className={`upload-zone ${dragging ? 'drag-over' : ''}`}
          onClick={() => fileRef.current?.click()}
          onDragOver={e => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          id="upload-dropzone"
        >
          <input
            ref={fileRef}
            type="file"
            accept={fileType === 'pdf' ? '.pdf' : '.jpg,.jpeg,.png'}
            onChange={e => setFile(e.target.files[0] || null)}
          />
          {file ? (
            <div>
              <div className="upload-icon">✅</div>
              <div style={{ color: '#63b3ed', fontWeight: 600 }}>{file.name}</div>
              <div className="upload-text" style={{ marginTop: 6 }}>
                {(file.size / 1024).toFixed(0)} KB · Click to change
              </div>
            </div>
          ) : (
            <div>
              <div className="upload-icon">📋</div>
              <div className="upload-text">
                <strong>Drag & drop</strong> or click to browse<br />
                <span style={{ fontSize: '0.8rem', marginTop: 4, display: 'block' }}>
                  {fileType === 'pdf' ? 'PDF files only' : 'JPG or PNG images only'}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ── Error ────────────────────────────────────────────────────────── */}
      {error && (
        <div className="alert alert-error" id="analyze-error">❌ {error}</div>
      )}

      {/* ── Progress ─────────────────────────────────────────────────────── */}
      {analyzing && (
        <div className="card">
          <div style={{ fontWeight: 600, marginBottom: 12, color: '#63b3ed' }}>
            🔄 Running AI Analysis Pipeline…
          </div>
          <div className="progress-bar-track">
            <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
          </div>
          <div className="steps-row" style={{ marginTop: 14 }}>
            {STEPS.map(({ step, label }) => (
              <span
                key={step}
                className={`step ${
                  step < activeStep ? 'step-done'
                  : step === activeStep ? 'step-active'
                  : 'step-pending'
                }`}
              >
                {step < activeStep ? '✓ ' : ''}{label}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* ── Analyze Button ────────────────────────────────────────────────── */}
      {!analyzing && (
        <button
          className="btn btn-primary"
          onClick={handleAnalyze}
          disabled={!file}
          id="analyze-btn"
          style={{ marginTop: 8 }}
        >
          🔬 &nbsp; Analyze Report
        </button>
      )}
    </div>
  )
}
