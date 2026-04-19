import { useState } from 'react'
import { exportTestCases } from '../api'

const TYPE_COLORS = {
  Positive: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  Negative: 'bg-red-500/20 text-red-400 border-red-500/30',
  Edge:     'bg-violet-500/20 text-violet-400 border-violet-500/30',
  Boundary: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  Security: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
}

const PRIORITY_COLORS = {
  P0: 'bg-red-500/20 text-red-400 border-red-500/30 font-bold',
  P1: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
  P2: 'bg-slate-500/20 text-slate-400 border-slate-500/30',
}

function EditableCell({ value, onChange, multiline }) {
  const base = "w-full bg-transparent text-xs text-slate-300 focus:outline-none focus:ring-1 focus:ring-indigo-500/50 rounded px-1 py-0.5 placeholder-slate-600"
  if (multiline) {
    return <textarea value={value} onChange={e => onChange(e.target.value)} rows={2} className={`${base} resize-none`} />
  }
  return <input type="text" value={value} onChange={e => onChange(e.target.value)} className={base} />
}

function BoltIcon() {
  return (
    <svg className="w-8 h-8 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75z" />
    </svg>
  )
}

export default function TestCaseTable({ testCases, setTestCases, issueId, meta, loading }) {
  const [exporting, setExporting] = useState(null)
  const [copied, setCopied] = useState(false)

  function updateCell(idx, field, value) {
    setTestCases(prev => prev.map((tc, i) => i === idx ? { ...tc, [field]: value } : tc))
  }

  function updateStep(idx, si, value) {
    setTestCases(prev => prev.map((tc, i) => {
      if (i !== idx) return tc
      const steps = [...tc.steps]; steps[si] = value
      return { ...tc, steps }
    }))
  }

  function copyTSV() {
    const headers = ['ID','Title','Type','Priority','Preconditions','Steps','Test Data','Expected Result','Linked Issue']
    const rows = testCases.map(tc => [
      tc.id, tc.title, tc.type, tc.priority, tc.preconditions,
      tc.steps.join(' | '), tc.test_data, tc.expected_result, tc.linked_jira_id,
    ])
    navigator.clipboard.writeText([headers, ...rows].map(r => r.join('\t')).join('\n'))
    setCopied(true); setTimeout(() => setCopied(false), 2000)
  }

  async function handleExport(format) {
    setExporting(format)
    try { await exportTestCases(testCases, issueId, format) }
    finally { setExporting(null) }
  }

  // Empty / loading state
  if (loading || testCases.length === 0) {
    return (
      <div className="rounded-2xl border border-white/10 bg-[#161b2e] flex flex-col items-center justify-center py-20 gap-4">
        {loading ? (
          <>
            <svg className="animate-spin h-8 w-8 text-indigo-500" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
            <p className="text-sm text-slate-400">Generating test cases…</p>
            <p className="text-xs text-slate-600">Usually takes 10–20 seconds</p>
          </>
        ) : (
          <>
            <BoltIcon />
            <p className="text-sm font-medium text-slate-400">No Test Cases Yet</p>
            <p className="text-xs text-slate-600 text-center max-w-xs">
              Connect to Jira, fetch an issue, and generate test cases.<br />They'll appear here.
            </p>
          </>
        )}
      </div>
    )
  }

  return (
    <div className="rounded-2xl border border-white/10 bg-[#161b2e] overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
        <div>
          <p className="text-sm font-semibold text-white">
            Generated Test Cases
            <span className="ml-2 text-xs font-normal text-slate-500">({testCases.length})</span>
          </p>
          {meta && (
            <p className="text-xs text-slate-500 mt-0.5">
              {(meta.latency_ms / 1000).toFixed(1)}s · {(meta.input_tokens + meta.output_tokens).toLocaleString()} tokens
            </p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            onClick={copyTSV}
            className="text-xs px-3 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-slate-300 transition-colors flex items-center gap-1.5"
          >
            {copied ? '✓ Copied!' : '📋 Copy TSV'}
          </button>
          <button
            onClick={() => handleExport('md')}
            disabled={exporting === 'md'}
            className="text-xs px-3 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-slate-300 disabled:opacity-50 transition-colors"
          >
            {exporting === 'md' ? '…' : '↓ Markdown'}
          </button>
          <button
            onClick={() => handleExport('csv')}
            disabled={exporting === 'csv'}
            className="text-xs px-3 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-slate-300 disabled:opacity-50 transition-colors"
          >
            {exporting === 'csv' ? '…' : '↓ CSV'}
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-white/5 text-[10px] text-slate-500 uppercase tracking-widest">
              <th className="px-4 py-3 text-left w-20">ID</th>
              <th className="px-4 py-3 text-left min-w-52">Title</th>
              <th className="px-4 py-3 text-left w-28">Type</th>
              <th className="px-4 py-3 text-left w-16">Pri</th>
              <th className="px-4 py-3 text-left min-w-44">Preconditions</th>
              <th className="px-4 py-3 text-left min-w-60">Steps</th>
              <th className="px-4 py-3 text-left min-w-36">Test Data</th>
              <th className="px-4 py-3 text-left min-w-52">Expected Result</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {testCases.map((tc, idx) => (
              <tr key={tc.id} className="hover:bg-white/[0.02] align-top transition-colors">
                <td className="px-4 py-3">
                  <span className="font-mono text-xs text-indigo-400">{tc.id}</span>
                </td>
                <td className="px-4 py-3">
                  <EditableCell value={tc.title} onChange={v => updateCell(idx, 'title', v)} />
                </td>
                <td className="px-4 py-3">
                  <span className={`text-[10px] px-2 py-0.5 rounded-full border ${TYPE_COLORS[tc.type] || 'bg-slate-500/20 text-slate-400 border-slate-500/30'}`}>
                    {tc.type}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <span className={`text-[10px] px-2 py-0.5 rounded-full border ${PRIORITY_COLORS[tc.priority] || 'bg-slate-500/20 text-slate-400 border-slate-500/30'}`}>
                    {tc.priority}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <EditableCell value={tc.preconditions} onChange={v => updateCell(idx, 'preconditions', v)} multiline />
                </td>
                <td className="px-4 py-3">
                  <div className="space-y-1">
                    {tc.steps.map((step, si) => (
                      <div key={si} className="flex gap-1.5 items-start">
                        <span className="text-[10px] text-slate-600 mt-1 shrink-0 w-3">{si + 1}.</span>
                        <input
                          type="text"
                          value={step}
                          onChange={e => updateStep(idx, si, e.target.value)}
                          className="flex-1 bg-transparent text-xs text-slate-300 focus:outline-none focus:ring-1 focus:ring-indigo-500/50 rounded px-1 py-0.5"
                        />
                      </div>
                    ))}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <EditableCell value={tc.test_data} onChange={v => updateCell(idx, 'test_data', v)} multiline />
                </td>
                <td className="px-4 py-3">
                  <EditableCell value={tc.expected_result} onChange={v => updateCell(idx, 'expected_result', v)} multiline />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
