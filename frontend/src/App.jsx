import { useEffect, useState } from 'react'

function App() {
  const [status, setStatus] = useState('Checking backend...')

  useEffect(() => {
    fetch('http://127.0.0.1:8000/health')
      .then(response => response.json())
      .then(data => setStatus(data.status))
      .catch(() => setStatus('Backend unavailable'))
  }, [])

  return (
    <div className="container py-5">
      <h1>NyayaSetu</h1>
      <p className="text-muted">
        Legal research assistant for BNS 2023
      </p>

      <div className="card p-3 mt-4">
        <h5>Backend connection</h5>
        <p className="mb-0">{status}</p>
      </div>
    </div>
  )
}

export default App