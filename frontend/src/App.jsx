
import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function App() {
  const [status, setStatus] = useState('Checking...')
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [sections, setSections] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then(response => {
        if (!response.ok) throw new Error()
        return response.json()
      })
      .then(data => setStatus(data.status))
      .catch(() => setStatus('Disconnected'))
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    if (!question.trim()) return

    setLoading(true)
    setError('')
    setAnswer('')
    setSections([])

    try {
      const response = await fetch(`${API_URL}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: question.trim() }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to process question.')
      }

      setAnswer(data.answer)
      setSections(data.retrieved || [])
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container-fluid bg-light min-vh-100 p-3 p-lg-4">
      <div className="row g-4">

        <div className="col-lg-4">
          <div className="bg-white rounded-4 shadow-sm p-4 h-100">
            <h2 className="fw-bold mb-1">NyayaSetu</h2>
            <p className="text-muted mb-4">
              Your BNS 2023 legal information assistant
            </p>

            <div className="mb-4">
              <div className="d-flex justify-content-between align-items-center">
                <label className={`form-label fw-semibold ${
                  status === 'healthy' ? 'text-success' : 'text-danger'
                }`}>
                  ● {status === 'healthy' ? 'Connected' : 'Disconnected'}
                </label>
              </div>
            </div>

            <form onSubmit={handleSubmit}>
              <label className="form-label fw-semibold">
                Describe your situation
              </label>

              <textarea
                className="form-control mb-3"
                rows="7"
                placeholder="Explain what happened or ask about a BNS section..."
                value={question}
                onChange={event => setQuestion(event.target.value)}
                disabled={loading}
              />

              <button
                type="submit"
                className="btn btn-primary w-100 py-2"
                disabled={loading || !question.trim()}
              >
                {loading ? 'Analysing...' : 'Ask NyayaSetu'}
              </button>
            </form>

            <div className="mt-4 small text-muted">
              <strong>Scope</strong>
              <p className="mb-0 mt-1">
                Currently covers offences under the Bharatiya Nyaya Sanhita,
                2023. It does not replace professional legal advice.
              </p>
            </div>
          </div>
        </div>

        <div className="col-lg-8">
          <div className="bg-white rounded-4 shadow-sm p-4 h-100">
            <h5 className="fw-bold mb-4">Legal Analysis</h5>

            {!answer && !loading && !error && (
              <div className="text-center text-muted py-5">
                <div className="display-5 mb-3">⚖</div>
                <h5>Welcome to NyayaSetu</h5>
                <p className="small">
                  Enter a legal question on the left to see relevant
                  BNS provisions and analysis here.
                </p>
              </div>
            )}

            {loading && (
              <div className="text-center py-5">
                <div className="spinner-border text-primary mb-3" />
                <p className="text-muted">
                  Retrieving legal provisions and generating an answer...
                </p>
              </div>
            )}

            {error && (
              <div className="alert alert-danger">{error}</div>
            )}

            {answer && (
              <>
                <div className="mb-4">
                  <h6 className="fw-bold mb-3">NyayaSetu Answer</h6>

                  <div className="nyaya-answer">
                    <ReactMarkdown>{answer}</ReactMarkdown>
                  </div>
                </div>

                <hr />

                <div className="mt-4">
                  <h6 className="fw-bold mb-3">
                    Retrieved BNS Sections
                  </h6>

                  <div className="d-flex flex-wrap gap-2">
                    {sections.map(section => (
                      <span
                        key={section.section}
                        className="badge bg-light text-dark border rounded-pill px-3 py-2"
                        style={{
                          fontSize: '0.85rem',
                          fontWeight: 500,
                          whiteSpace: 'normal',
                          textAlign: 'left',
                        }}
                      >
                        § {section.section} · {section.title}
                      </span>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      <footer className="text-center text-muted small mt-4">
        NyayaSetu · AI-powered legal information · BNS 2023
      </footer>
    </div>
  )
}

export default App