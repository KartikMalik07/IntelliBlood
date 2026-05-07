import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { API_BASE } from '../lib/api.js'

const DIET_OPTIONS = [
  { value: 'vegetarian',    label: '🥦 Vegetarian' },
  { value: 'eggetarian',    label: '🥚 Eggetarian' },
  { value: 'non-vegetarian', label: '🍗 Non-Vegetarian' },
]

const GOAL_OPTIONS = [
  { value: 'weight_loss',     label: '⚖️ Weight Loss' },
  { value: 'maintenance',     label: '⚡ Maintenance' },
  { value: 'weight_gain',     label: '📈 Weight Gain' },
  { value: 'muscle_building', label: '💪 Muscle Building' },
]

const MEAL_CARDS = [
  { key: 'breakfast', icon: '🌅', title: 'Breakfast' },
  { key: 'lunch',     icon: '☀️', title: 'Lunch' },
  { key: 'dinner',    icon: '🌙', title: 'Dinner' },
  { key: 'snacks',    icon: '🍎', title: 'Snacks' },
]

export default function Diet({ currentReport }) {
  const navigate = useNavigate()

  const [diet, setDiet]         = useState('vegetarian')
  const [goal, setGoal]         = useState('maintenance')
  const [plan, setPlan]         = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState('')

  if (!currentReport) {
    return (
      <div>
        <h1 className="page-title">🥗 Diet Recommendations</h1>
        <div className="empty-state">
          <div className="empty-icon">🩺</div>
          <p className="empty-text">Analyze a blood test report first, then come back for personalised diet recommendations.</p>
          <button className="btn btn-secondary" onClick={() => navigate('/')} style={{ marginTop: 20 }}>
            📤 Upload a Report
          </button>
        </div>
      </div>
    )
  }

  async function generatePlan() {
    setError(''); setLoading(true); setPlan(null)
    try {
      const { data } = await axios.post(`${API_BASE}/api/diet`, {
        report_id:       currentReport.report_id,
        diet_preference: diet,
        fitness_goal:    goal,
      })
      setPlan(data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">🥗 Diet Recommendations</h1>
      <p className="page-subtitle">Personalised meal plan based on your blood test results — generated instantly, no guesswork.</p>

      {/* ── Preferences ──────────────────────────────────────────────────── */}
      <div className="card">
        <div style={{ fontWeight: 700, color: '#63b3ed', marginBottom: 16 }}>
          🎯 Your Preferences
        </div>
        <div className="form-row">
          <div className="form-group">
            <label htmlFor="diet-pref">Diet Preference</label>
            <select id="diet-pref" value={diet} onChange={e => setDiet(e.target.value)}>
              {DIET_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="fitness-goal">Fitness Goal</label>
            <select id="fitness-goal" value={goal} onChange={e => setGoal(e.target.value)}>
              {GOAL_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
        </div>

        <button
          className="btn btn-primary"
          onClick={generatePlan}
          disabled={loading}
          id="generate-diet-btn"
          style={{ marginTop: 8 }}
        >
          {loading ? '⏳ Generating…' : '🥗 Generate My Plan'}
        </button>
      </div>

      {error && <div className="alert alert-error">❌ {error}</div>}

      {/* ── Results ──────────────────────────────────────────────────────── */}
      {plan && (
        <>
          {/* Issues detected */}
          <div className="card">
            <div style={{ fontWeight: 700, color: '#63b3ed', marginBottom: 12 }}>
              🩺 Issues Detected from Your Report
            </div>
            <div>
              {plan.issues_detected.map((issue, i) => (
                <span
                  key={i}
                  className={issue.includes('No major') ? 'issue-tag issue-tag-ok' : 'issue-tag'}
                >
                  {issue.includes('No major') ? '✅' : '⚠️'} {issue}
                </span>
              ))}
            </div>
          </div>

          {/* Calorie guidance */}
          <div className="alert alert-info" style={{ marginBottom: 16 }}>
            ⚡ <strong>Calorie Guidance:</strong> {plan.calorie_guidance}
          </div>

          {/* Meal plan cards */}
          <div style={{ fontWeight: 700, color: '#e2e8f0', marginBottom: 14, fontSize: '1rem' }}>
            🍽️ Your Daily Meal Plan
          </div>
          <div className="diet-grid">
            {MEAL_CARDS.map(({ key, icon, title }) => (
              <div key={key} className="diet-card">
                <div className="diet-card-icon">{icon}</div>
                <div className="diet-card-title">{title}</div>
                <div className="diet-card-body">{plan.meal_plan[key]}</div>
              </div>
            ))}
          </div>

          {/* Priority foods */}
          <div className="card">
            <div className="diet-card-title" style={{ marginBottom: 10 }}>✅ Priority Foods to Include</div>
            <div>
              {plan.priority_foods.map((f, i) => (
                <span key={i} className="food-tag">{f}</span>
              ))}
            </div>
          </div>

          {/* Avoid */}
          {plan.avoid.length > 0 && (
            <div className="card">
              <div className="diet-card-title" style={{ marginBottom: 10, color: '#fca5a5' }}>
                🚫 Foods / Habits to Avoid
              </div>
              <div>
                {plan.avoid.map((f, i) => (
                  <span key={i} className="food-tag avoid-tag">{f}</span>
                ))}
              </div>
            </div>
          )}

          {/* Supplements */}
          {plan.supplements.length > 0 && (
            <div className="card">
              <div className="diet-card-title" style={{ marginBottom: 10, color: '#d8b4fe' }}>
                💊 Suggested Supplements
              </div>
              <div>
                {plan.supplements.map((s, i) => (
                  <span key={i} className="food-tag supp-tag">{s}</span>
                ))}
              </div>
              <div className="alert alert-warning" style={{ marginTop: 14, fontSize: '0.8rem' }}>
                ⚠️ Always consult your doctor before starting any supplement.
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
