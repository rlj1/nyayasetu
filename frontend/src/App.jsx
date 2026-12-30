
function App() {
  return (
    <div className="container py-5">
      <h1 className="mb-2">NyayaSetu</h1>
      <p className="text-muted">
        Legal research assistant for Bharatiya Nyaya Sanhita, 2023
      </p>

      <div className="card p-4 mt-4">
        <label className="form-label fw-semibold">
          Ask a legal research question
        </label>

        <textarea
          className="form-control mb-3"
          rows="3"
          placeholder="Enter your question..."
        />

        <button className="btn btn-primary align-self-start">
          Search provisions
        </button>
      </div>

      <p className="text-muted small mt-4">
        For legal education and research only. Not legal advice.
      </p>
    </div>
  )
}

export default App