import { useCallback, useEffect, useState } from 'react'
import './App.css'

const SAMPLE_FALLBACK = `SPARK {
  x = 10;
  y = x + 5;
  PROBE (x > 5) {
    ECHO(y);
  }
  STILL;
}
QUENCH
`

async function analyzeSource(sourceText) {
  const res = await fetch('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source: sourceText }),
  })
  if (!res.ok) {
    throw new Error('Compiler service unavailable.')
  }
  return res.json()
}

export default function App() {
  const [source, setSource] = useState(SAMPLE_FALLBACK)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState(null)
  const [errorDemos, setErrorDemos] = useState([])

  useEffect(() => {
    let cancel = false
    ;(async () => {
      try {
        const res = await fetch('/api/sample-good')
        const j = await res.json()
        if (!cancel && j.source) setSource(j.source)
      } catch {
        /* keep built-in sample in editor */
      }
      try {
        const r = await fetch('/api/error-demos')
        const j = await r.json()
        if (!cancel) setErrorDemos(j.demos ?? [])
      } catch {
        /* optional */
      }
    })()
    return () => {
      cancel = true
    }
  }, [])

  const pickErrorExample = useCallback((demo) => {
    setSource(demo.source)
    setData(null)
    setNotice('This program illustrates an error.')
  }, [])

  const run = async () => {
    setLoading(true)
    setNotice(null)
    try {
      setData(await analyzeSource(source))
    } catch {
      setNotice('Compiler service unavailable.')
      setData(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="gb-app">
      <header className="gb-header">
        <h1>GlowByte</h1>
        <p className="gb-tagline">MiniLang compiler</p>
      </header>

      <div className="gb-toolbar">
        <button type="button" className="gb-btn gb-btn-primary" onClick={run} disabled={loading}>
          {loading ? 'Working…' : 'Run compiler'}
        </button>
        <button
          type="button"
          className="gb-btn"
          onClick={() =>
            fetch('/api/sample-good')
              .then((r) => r.json())
              .then((j) => {
                setSource(j.source ?? SAMPLE_FALLBACK)
                setData(null)
                setNotice(null)
              })
              .catch(() => setNotice('Could not load example.'))
          }
        >
          Load example
        </button>

        <label className="gb-picker">
          Error examples
          <select
            aria-label="Pick a program that contains an error"
            defaultValue=""
            onChange={(e) => {
              const i = Number(e.target.value)
              if (!Number.isNaN(i) && errorDemos[i]) pickErrorExample(errorDemos[i])
            }}
          >
            <option value="" disabled>
              Pick…
            </option>
            {errorDemos.map((d, i) => (
              <option key={`demo-${i}`} value={String(i)}>
                {d.title}
              </option>
            ))}
          </select>
        </label>
      </div>

      {notice && <aside className="gb-notice">{notice}</aside>}

      <main className="gb-main">
        <section className="gb-panel gb-source">
          <h2>Program</h2>
          <textarea
            spellCheck="false"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            rows={14}
          />
          <ul className="gb-quickref">
            <li>
              <strong>Keywords</strong> SPARK QUENCH PROBE ECHO STILL
            </li>
            
          </ul>
        </section>

        <section className="gb-panel gb-output">
          <h2>Output</h2>
          {!data && !loading && (
            <p className="gb-muted">Run the compiler to see tokens, a syntax check, and intermediate code.</p>
          )}

          {data?.lexicalError && (
            <div className="gb-block gb-err">
              <h3>Lexical analysis</h3>
              <pre>{data.lexicalError.message}</pre>
              <p className="gb-loc">
                Line {data.lexicalError.line}, column {data.lexicalError.col}
              </p>
            </div>
          )}

          {data?.tokens && !data.lexicalError && (
            <div className="gb-block">
              <h3>Token table</h3>
              <div className="gb-table-scroll">
                <table className="gb-table">
                  <thead>
                    <tr>
                      <th>Kind</th>
                      <th>Text</th>
                      <th>Line</th>
                      <th>Col</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.tokens.map((t, idx) => (
                      <tr key={`${idx}-${t.line}-${t.col}-${t.lexeme}`}>
                        <td>{t.category}</td>
                        <td>{t.lexeme || '(empty)'}</td>
                        <td>{t.line}</td>
                        <td>{t.col}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {!data?.lexicalError && data?.syntaxError && (
            <div className="gb-block gb-err">
              <h3>Syntax analysis</h3>
              <pre>{data.syntaxError}</pre>
            </div>
          )}

          {data?.syntaxOk && data?.intermediate && (
            <>
              <div className="gb-block gb-ok">
                <h3>Syntax</h3>
                <p>Valid GlowByte program.</p>
              </div>
              <div className="gb-block">
                <h3>Intermediate code</h3>
                <pre className="gb-ir">{data.intermediate.join('\n')}</pre>
              </div>
            </>
          )}
        </section>
      </main>
    </div>
  )
}
