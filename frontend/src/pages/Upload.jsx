import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_BASE } from '../lib/api.js'
import { useAuth } from '../contexts/AuthContext.jsx'


const HEALTH_FACTS = [
  '💧 Staying well hydrated can improve blood viscosity and circulation.',
  '🫀 Regular aerobic exercise increases HDL (good) cholesterol levels.',
  '🥬 Vitamin C in citrus fruits dramatically boosts iron absorption.',
  '😴 Poor sleep is linked to higher blood glucose and cortisol levels.',
  '🧠 Omega-3 fatty acids support both brain function and lipid profiles.',
  '☀️ Just 15–20 minutes of sunlight daily helps maintain Vitamin D levels.',
  '🥗 A Mediterranean diet reduces inflammation markers like CRP and ESR.',
  '🚶 Walking 30 minutes daily improves insulin sensitivity significantly.',
  '🧄 Garlic contains allicin, which naturally helps lower blood pressure.',
  '🫐 Berries are packed with antioxidants that protect blood vessel walls.',
  '🥚 Eggs contain all essential amino acids — a complete protein source.',
  '🍵 Green tea is rich in catechins that support healthy cholesterol levels.',
  '💪 Resistance training raises basal metabolic rate and improves glucose control.',
  '🌊 Deep breathing activates the parasympathetic system, reducing cortisol.',
  '🌿 Turmeric (curcumin) has powerful anti-inflammatory effects on the body.',
]

const STEP_LABELS = [
  'Extracting blood parameters…',
  'Checking biomarker ranges…',
  'Running AI interpretation…',
  'Generating personalised insights…',
  'Finalising your report…',
]

function BreathingLoader({ activeStep, progress }) {
  const [factIdx, setFactIdx] = useState(0)
  const [breathPhase, setBreathPhase] = useState('Breathe in…')

  useEffect(() => {
    const factsInterval = setInterval(() => {
      setFactIdx(i => (i + 1) % HEALTH_FACTS.length)
    }, 6000)
    return () => clearInterval(factsInterval)
  }, [])

  useEffect(() => {
    // 8-second breath cycle: 4s in, 2s hold, 4s out
    const phases = [
      { text: 'Breathe in…',  duration: 4000 },
      { text: 'Hold…',        duration: 2000 },
      { text: 'Breathe out…', duration: 4000 },
    ]
    let idx = 0
    function tick() {
      setBreathPhase(phases[idx].text)
      const t = setTimeout(() => {
        idx = (idx + 1) % phases.length
        tick()
      }, phases[idx].duration)
      return t
    }
    const t = tick()
    return () => clearTimeout(t)
  }, [])

  const stepLabel = activeStep > 0 && activeStep <= STEP_LABELS.length
    ? STEP_LABELS[activeStep - 1]
    : 'Initialising analysis…'

  return (
    <div className="card">
      {/* Step indicator */}
      <div style={{ textAlign: 'center', color: '#63b3ed', fontWeight: 600, marginBottom: 4 }}>
        🔬 AI Analysis Running
      </div>
      <div style={{ textAlign: 'center', color: '#94a3b8', fontSize: '0.82rem', marginBottom: 12 }}>
        {stepLabel}
      </div>

      {/* Progress bar */}
      <div className="progress-bar-track" style={{ marginBottom: 24 }}>
        <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
      </div>

      {/* Step chips */}
      <div className="steps-row" style={{ marginBottom: 28 }}>
        {[1,2,3,4].map(s => (
          <span key={s} className={`step ${
            s < activeStep ? 'step-done' : s === activeStep ? 'step-active' : 'step-pending'
          }`}>
            {s < activeStep ? '✓ ' : ''}
            {['🔬 Analyst','📚 Researcher','💡 Advisor','⚙️ Extraction'][s-1]}
          </span>
        ))}
      </div>

      {/* Breathing animation */}
      <div className="breathe-wrapper">
        <div className="breathe-circle-outer">
          <div className="breathe-circle-inner" />
        </div>
        <div className="breathe-text">{breathPhase}</div>
        <p className="breathe-sub">Take a moment to relax while we analyse your report</p>

        {/* Health fact */}
        <div className="facts-box">
          <div key={factIdx} className="fact-item">
            {HEALTH_FACTS[factIdx]}
          </div>
        </div>
      </div>
    </div>
  )
}

const STEPS = [
  { step: 1, label: '🔬 Blood Test Analyst' },
  { step: 2, label: '📚 Research Specialist' },
  { step: 3, label: '💡 Health Advisor' },
  { step: 4, label: '⚙️ Parameter Extraction' },
]

export default function Upload({ setCurrentReport }) {
  const navigate = useNavigate()
  const fileRef  = useRef(null)
  const { user } = useAuth()

  const [fileType, setFileType]     = useState('pdf')
  const [file, setFile]             = useState(null)
  const [dragging, setDragging]     = useState(false)
  const [analyzing, setAnalyzing]   = useState(false)
  const [progress, setProgress]     = useState(0)
  const [activeStep, setActiveStep] = useState(0)
  const [error, setError]           = useState('')

  // Pre-filled from user profile (still editable)
  const [name, setName]           = useState(() => user?.name || '')
  const [age, setAge]             = useState(() => user?.age  ? String(user.age) : '')
  const [sex, setSex]             = useState(() => user?.sex  || '')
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
      const token = localStorage.getItem('ib_token')
      const resp = await fetch(`${API_BASE}/api/analyze`, {
        method: 'POST',
        body: form,
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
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

      {/* ── Breathing Loader + Health Facts ──────────────────────────────── */}
      {analyzing && (
        <BreathingLoader activeStep={activeStep} progress={progress} />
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
