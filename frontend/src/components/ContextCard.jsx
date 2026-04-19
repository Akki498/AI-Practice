function BookIcon() {
  return (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
    </svg>
  )
}

const PRIORITY_BADGE = {
  Highest: 'bg-red-500/20 text-red-400 border-red-500/30',
  High:    'bg-orange-500/20 text-orange-400 border-orange-500/30',
  Medium:  'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  Low:     'bg-blue-500/20 text-blue-400 border-blue-500/30',
  Lowest:  'bg-slate-500/20 text-slate-400 border-slate-500/30',
}

export default function ContextCard({ issue, loading }) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-white/10 bg-[#161b2e] p-5">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-8 h-8 rounded-lg bg-cyan-500/20 flex items-center justify-center text-cyan-400">
            <BookIcon />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">Issue Context</p>
            <p className="text-xs text-slate-400">Fetching issue details…</p>
          </div>
        </div>
        <div className="space-y-2 animate-pulse">
          <div className="h-3 bg-white/5 rounded w-3/4" />
          <div className="h-3 bg-white/5 rounded w-1/2" />
          <div className="h-3 bg-white/5 rounded w-5/6" />
          <div className="h-3 bg-white/5 rounded w-2/3" />
        </div>
      </div>
    )
  }

  if (!issue) {
    return (
      <div className="rounded-2xl border border-white/10 bg-[#161b2e] p-5">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-8 h-8 rounded-lg bg-cyan-500/20 flex items-center justify-center text-cyan-400">
            <BookIcon />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">Issue Context</p>
            <p className="text-xs text-slate-400">Fetch an issue to see its details</p>
          </div>
        </div>
        <div className="space-y-2">
          <div className="h-2.5 bg-white/5 rounded w-3/4" />
          <div className="h-2.5 bg-white/5 rounded w-1/2" />
          <div className="h-2.5 bg-white/5 rounded w-5/6" />
        </div>
      </div>
    )
  }

  const priorityClass = PRIORITY_BADGE[issue.priority] || 'bg-slate-500/20 text-slate-400 border-slate-500/30'

  return (
    <div className="rounded-2xl border border-white/10 bg-[#161b2e] p-5">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-8 h-8 rounded-lg bg-cyan-500/20 flex items-center justify-center text-cyan-400">
          <BookIcon />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-white">Issue Context</p>
          <p className="text-xs text-slate-400 truncate">{issue.summary}</p>
        </div>
      </div>

      {/* Badges */}
      <div className="flex flex-wrap gap-1.5 mb-4">
        <span className="text-xs px-2 py-0.5 rounded-full border bg-indigo-500/20 text-indigo-400 border-indigo-500/30 font-mono font-semibold">
          {issue.id}
        </span>
        <span className="text-xs px-2 py-0.5 rounded-full border bg-slate-500/20 text-slate-400 border-slate-500/30">
          {issue.issue_type}
        </span>
        <span className={`text-xs px-2 py-0.5 rounded-full border ${priorityClass}`}>
          {issue.priority}
        </span>
        {issue.components?.map(c => (
          <span key={c} className="text-xs px-2 py-0.5 rounded-full border bg-violet-500/20 text-violet-400 border-violet-500/30">
            {c}
          </span>
        ))}
      </div>

      <div className="space-y-3">
        <div>
          <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-widest mb-1.5">Description</p>
          <p className="text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-36 overflow-y-auto scrollbar-thin">
            {issue.description}
          </p>
        </div>
        {issue.acceptance_criteria && (
          <div>
            <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-widest mb-1.5">Acceptance Criteria</p>
            <p className="text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-28 overflow-y-auto">
              {issue.acceptance_criteria}
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
