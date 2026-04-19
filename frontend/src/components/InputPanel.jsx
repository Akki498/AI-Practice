import { useState } from 'react'

const LLM_PROVIDERS = [
  { value: 'llama-3.3-70b-versatile',   label: 'Llama 3.3 70B',  sub: 'Groq · Free',    icon: '⚡' },
  { value: 'llama3-70b-8192',           label: 'Llama 3 70B',    sub: 'Groq · Free',    icon: '⚡' },
  { value: 'gemma2-9b-it',              label: 'Gemma 2 9B',     sub: 'Groq · Free',    icon: '⚡' },
  { value: 'deepseek-r1-distill-llama-70b', label: 'DeepSeek R1', sub: 'Groq · Free',   icon: '⚡' },
  { value: 'gemini-1.5-flash',          label: 'Gemini 1.5 Flash', sub: 'Google · Free', icon: '✦' },
  { value: 'gemini-1.5-pro',            label: 'Gemini 1.5 Pro',   sub: 'Google · Free', icon: '✦' },
  { value: 'mistral-small-latest',      label: 'Mistral Small',  sub: 'Mistral · Free', icon: '◆' },
  { value: 'open-mistral-nemo',         label: 'Mistral Nemo',   sub: 'Mistral · Free', icon: '◆' },
]

const TEMPLATES = [
  { value: 'functional', label: '⚙ Functional' },
  { value: 'regression', label: '🔁 Regression' },
  { value: 'smoke',      label: '💨 Smoke' },
  { value: 'edge',       label: '⚠ Edge Cases' },
  { value: 'security',   label: '🔒 Security' },
  { value: 'custom',     label: '✏ Custom YAML' },
]

function SearchIcon() {
  return (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
    </svg>
  )
}

function SparkleIcon() {
  return (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
    </svg>
  )
}

export default function InputPanel({ connected, onGenerate, loading, llmProvider, setLlmProvider }) {
  const [issueId, setIssueId] = useState('')
  const [template, setTemplate] = useState('functional')
  const [customYaml, setCustomYaml] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    if (!issueId.trim()) return
    onGenerate(issueId.trim().toUpperCase(), template, template === 'custom' ? customYaml : null)
  }

  return (
    <div className="rounded-2xl border border-white/10 bg-[#161b2e] p-5">
      {/* Header */}
      <div className="flex items-center gap-3 mb-5">
        <div className="w-8 h-8 rounded-lg bg-violet-500/20 flex items-center justify-center text-violet-400">
          <SearchIcon />
        </div>
        <div>
          <p className="text-sm font-semibold text-white">Issue Lookup</p>
          <p className="text-xs text-slate-400">Fetch a Jira issue and configure generation</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Issue ID + Fetch */}
        <div>
          <label className="block text-xs font-medium text-slate-400 mb-1.5">Jira Issue ID</label>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="e.g. PROJ-123"
              value={issueId}
              onChange={e => setIssueId(e.target.value)}
              className="flex-1 bg-[#0f1117] border border-white/10 rounded-lg px-3 py-2 text-sm font-mono text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/50 transition-colors"
            />
            <button
              type="submit"
              disabled={!connected || loading || !issueId.trim()}
              className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors flex items-center gap-1.5 whitespace-nowrap"
            >
              {loading ? (
                <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
              ) : <SearchIcon />}
              {loading ? 'Working…' : 'Fetch'}
            </button>
          </div>
          {!connected && (
            <p className="mt-1.5 text-xs text-amber-500/80">Connect to Jira first</p>
          )}
        </div>

        {/* LLM Provider */}
        <div>
          <label className="flex items-center gap-1.5 text-xs font-medium text-slate-400 mb-2">
            <SparkleIcon />
            LLM Provider
          </label>
          <div className="grid grid-cols-2 gap-2">
            {LLM_PROVIDERS.map(p => (
              <button
                key={p.value}
                type="button"
                onClick={() => setLlmProvider(p.value)}
                className={`relative text-left px-3 py-2.5 rounded-xl border transition-all ${
                  llmProvider === p.value
                    ? 'border-indigo-500 bg-indigo-600/20 text-white'
                    : 'border-white/10 bg-[#0f1117] text-slate-400 hover:border-white/20 hover:text-slate-300'
                }`}
              >
                {llmProvider === p.value && (
                  <span className="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-indigo-400" />
                )}
                <span className="text-base leading-none block mb-0.5">{p.icon}</span>
                <span className="text-xs font-semibold block">{p.label}</span>
                <span className="text-[10px] text-slate-500 block">{p.sub}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Template */}
        <div>
          <label className="block text-xs font-medium text-slate-400 mb-1.5">
            <span className="mr-1">📋</span> Test Template
          </label>
          <select
            value={template}
            onChange={e => setTemplate(e.target.value)}
            className="w-full bg-[#0f1117] border border-white/10 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/50 transition-colors"
          >
            {TEMPLATES.map(t => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>

        {template === 'custom' && (
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">Custom Template YAML</label>
            <textarea
              rows={5}
              placeholder={'name: My Template\ncoverage_categories:\n  - Positive: ...'}
              value={customYaml}
              onChange={e => setCustomYaml(e.target.value)}
              className="w-full bg-[#0f1117] border border-white/10 rounded-lg px-3 py-2 text-xs font-mono text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500/50 transition-colors resize-none"
            />
          </div>
        )}
      </form>
    </div>
  )
}
