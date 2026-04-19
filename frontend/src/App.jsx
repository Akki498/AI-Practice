import { useState } from 'react'
import ConnectionPanel from './components/ConnectionPanel'
import InputPanel from './components/InputPanel'
import ContextCard from './components/ContextCard'
import TestCaseTable from './components/TestCaseTable'
import { generateTestCases } from './api'

export default function App() {
  const [creds, setCreds] = useState({ base_url: '', email: '', api_token: '' })
  const [connected, setConnected] = useState(false)
  const [llmProvider, setLlmProvider] = useState('llama-3.3-70b-versatile')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [issue, setIssue] = useState(null)
  const [testCases, setTestCases] = useState([])
  const [meta, setMeta] = useState(null)

  async function handleGenerate(issueId, template, customYaml) {
    setLoading(true)
    setError(null)
    setIssue(null)
    setTestCases([])
    setMeta(null)
    try {
      const result = await generateTestCases(creds, issueId, template, customYaml, llmProvider)
      setIssue(result.issue)
      setTestCases(result.test_cases)
      setMeta({ latency_ms: result.latency_ms, input_tokens: result.input_tokens, output_tokens: result.output_tokens })
    } catch (err) {
      const detail = err.response?.data?.detail
      setError(typeof detail === 'string' ? detail : JSON.stringify(detail) || 'An unexpected error occurred.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0f1117]">
      {/* Top bar */}
      <header className="border-b border-white/10 bg-[#0f1117]/80 backdrop-blur-sm px-8 py-3.5 flex items-center gap-3 sticky top-0 z-10">
        <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center">
          <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
          </svg>
        </div>
        <span className="text-sm font-semibold text-white">Jira Test Case Generator</span>
        <div className="ml-auto flex items-center gap-2">
          {connected && (
            <span className="flex items-center gap-1.5 text-xs text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              Connected
            </span>
          )}
          <span className="text-xs text-slate-600">Powered by AI</span>
        </div>
      </header>

      <main className="max-w-screen-2xl mx-auto px-6 py-6 grid grid-cols-[300px_1fr] gap-5 items-start">
        {/* Sidebar */}
        <div className="space-y-4 sticky top-[57px]">
          <ConnectionPanel creds={creds} setCreds={setCreds} onConnected={setConnected} />
          <InputPanel
            connected={connected}
            onGenerate={handleGenerate}
            loading={loading}
            llmProvider={llmProvider}
            setLlmProvider={setLlmProvider}
          />
        </div>

        {/* Main content */}
        <div className="space-y-4 min-w-0">
          {/* Error banner */}
          {error && !loading && (
            <div className="rounded-2xl border border-red-500/30 bg-red-500/10 px-5 py-4 flex items-start gap-3">
              <svg className="w-4 h-4 text-red-400 mt-0.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <div>
                <p className="text-sm font-medium text-red-400">Generation failed</p>
                <p className="text-xs text-red-400/70 mt-0.5">{error}</p>
              </div>
            </div>
          )}

          {/* Context card — always visible */}
          <ContextCard issue={issue} loading={loading} />

          {/* Test case table */}
          <TestCaseTable
            testCases={testCases}
            setTestCases={setTestCases}
            issueId={issue?.id || ''}
            meta={meta}
            loading={loading}
          />
        </div>
      </main>
    </div>
  )
}
