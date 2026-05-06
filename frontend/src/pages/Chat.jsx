import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { API_BASE } from '../lib/api.js'

const SUGGESTIONS = [
  'What does my hemoglobin level mean?',
  'Should I be worried about my abnormal results?',
  'What foods should I eat based on my results?',
  'When should I retest my blood?',
]

export default function Chat({ currentReport }) {
  const navigate = useNavigate()
  const [messages, setMessages] = useState([])
  const [input, setInput]       = useState('')
  const [loading, setLoading]   = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  if (!currentReport) {
    return (
      <div>
        <h1 className="page-title">💬 Follow-Up Chat</h1>
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <p className="empty-text">Analyze a report first, then come back to chat about your results.</p>
          <button className="btn btn-secondary" onClick={() => navigate('/')} style={{ marginTop: 20 }}>
            📤 Upload a Report
          </button>
        </div>
      </div>
    )
  }

  async function sendMessage(text) {
    if (!text.trim() || loading) return
    const userMsg = { role: 'user', content: text }
    const newMessages = [...messages, userMsg]
    setMessages(newMessages)
    setInput('')
    setLoading(true)

    try {
      const { data } = await axios.post(`${API_BASE}/api/chat`, {
        report_id: currentReport.report_id,
        message: text,
        history: messages,
      })
      setMessages([...newMessages, { role: 'assistant', content: data.reply }])
    } catch (e) {
      setMessages([...newMessages, { role: 'assistant', content: `⚠️ Error: ${e.message}` }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">💬 Follow-Up Chat</h1>
      <p className="page-subtitle">Ask follow-up questions about your blood test results.</p>

      {/* Suggestions */}
      {messages.length === 0 && (
        <div>
          <div style={{ fontWeight: 600, color: '#94a3b8', marginBottom: 12, fontSize: '0.85rem' }}>
            💡 Suggested questions:
          </div>
          <div className="suggestions-grid">
            {SUGGESTIONS.map((q, i) => (
              <button
                key={i}
                className="suggestion-btn"
                onClick={() => sendMessage(q)}
                id={`suggestion-${i}`}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="chat-container">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`chat-bubble ${m.role === 'user' ? 'chat-user' : 'chat-ai'}`}
          >
            <span style={{ marginRight: 8 }}>{m.role === 'user' ? '🧑' : '🩸'}</span>
            {m.content}
          </div>
        ))}

        {loading && (
          <div className="chat-bubble chat-ai">
            <span>🩸</span>
            <span style={{ color: '#64748b', marginLeft: 8 }}>Thinking…</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="chat-form">
        <input
          type="text"
          placeholder="Ask anything about your results…"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendMessage(input)}
          disabled={loading}
          id="chat-input"
        />
        <button
          className="btn btn-primary"
          style={{ width: 'auto', padding: '10px 24px' }}
          onClick={() => sendMessage(input)}
          disabled={loading || !input.trim()}
          id="chat-send-btn"
        >
          Send →
        </button>
      </div>

      {messages.length > 0 && (
        <button
          className="btn btn-ghost"
          style={{ marginTop: 12, width: 'auto' }}
          onClick={() => setMessages([])}
          id="clear-chat-btn"
        >
          🗑️ Clear Chat
        </button>
      )}
    </div>
  )
}
