interface InsightPanelProps {
  category?: string;
  urgency?: "HIGH" | "MEDIUM" | "LOW";
  routing?: string;
  confidence?: string;
}

const urgencyStyles: Record<string, { bg: string; text: string; dot: string }> = {
  HIGH: { bg: "bg-red-500/10", text: "text-red-400", dot: "bg-red-500" },
  MEDIUM: { bg: "bg-amber-500/10", text: "text-amber-400", dot: "bg-amber-500" },
  LOW: { bg: "bg-emerald-500/10", text: "text-emerald-400", dot: "bg-emerald-500" }
};

const confidenceColors: Record<string, string> = {
  High: "text-emerald-400",
  Medium: "text-amber-400",
  Low: "text-red-400"
};

export default function InsightPanel({ category, urgency, routing, confidence }: InsightPanelProps) {
  if (!category && !urgency && !routing && !confidence) {
    return null;
  }

  const urgencyStyle = urgency ? urgencyStyles[urgency] : null;

  return (
    <div className="rounded-xl border border-dark-600 bg-dark-800/50 p-3">
      <div className="flex items-center gap-2 text-xs font-medium text-slate-400">
        <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
        </svg>
        Ticket Analysis
      </div>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {/* Category */}
        <div className="rounded-lg bg-dark-700/50 p-2">
          <span className="text-xs text-slate-500">Category</span>
          <p className="text-sm font-medium text-white">{category || "N/A"}</p>
        </div>
        
        {/* Urgency */}
        <div className="rounded-lg bg-dark-700/50 p-2">
          <span className="text-xs text-slate-500">Urgency</span>
          <div className="mt-0.5 flex items-center gap-1.5">
            {urgencyStyle && <div className={`h-2 w-2 rounded-full ${urgencyStyle.dot}`} />}
            <span className={`text-sm font-medium ${urgencyStyle?.text || "text-slate-300"}`}>
              {urgency || "N/A"}
            </span>
          </div>
        </div>
        
        {/* Routing */}
        <div className="rounded-lg bg-dark-700/50 p-2">
          <span className="text-xs text-slate-500">Routing</span>
          <p className="truncate text-sm font-medium text-white">{routing || "N/A"}</p>
        </div>
        
        {/* Confidence */}
        <div className="rounded-lg bg-dark-700/50 p-2">
          <span className="text-xs text-slate-500">Confidence</span>
          <p className={`text-sm font-medium ${confidenceColors[confidence || ""] || "text-slate-300"}`}>
            {confidence || "N/A"}
          </p>
        </div>
      </div>
    </div>
  );
}
