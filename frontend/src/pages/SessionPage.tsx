import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import { useChatStore } from "../store/chatStore";
import { useUiStore } from "../store/uiStore";

const HistoryIcon = () => (
  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

const ChatIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
  </svg>
);

const ArrowIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
  </svg>
);

export default function SessionPage() {
  const navigate = useNavigate();
  const sessions = useChatStore((state) => state.sessions);
  const loadingSessions = useChatStore((state) => state.loadingSessions);
  const fetchSessions = useChatStore((state) => state.fetchSessions);
  const pushToast = useUiStore((state) => state.pushToast);

  useEffect(() => {
    fetchSessions().catch((error) => {
      pushToast(error instanceof Error ? error.message : "Unable to load sessions", "error");
    });
  }, [fetchSessions, pushToast]);

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <main className="flex h-screen overflow-hidden bg-dark-900">
      <Sidebar />

      <section className="flex-1 overflow-y-auto p-6 md:p-8">
        <div className="mx-auto max-w-4xl">
          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow">
              <HistoryIcon />
            </div>
            <div>
              <h2 className="font-display text-2xl font-bold text-white">Session History</h2>
              <p className="text-sm text-slate-400">Review and continue previous conversations</p>
            </div>
          </div>

          {/* Stats */}
          <div className="grid gap-4 mb-6 grid-cols-2 md:grid-cols-3">
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Total Sessions</p>
              <p className="text-2xl font-bold text-white">{sessions.length}</p>
            </div>
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Active</p>
              <p className="text-2xl font-bold text-emerald-400">
                {sessions.filter((s) => s.is_active).length}
              </p>
            </div>
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Total Messages</p>
              <p className="text-2xl font-bold text-primary-400">
                {sessions.reduce((sum, s) => sum + (s.message_count || 0), 0)}
              </p>
            </div>
          </div>

          {/* Sessions list */}
          <div className="space-y-3">
            {loadingSessions && (
              <div className="flex items-center justify-center gap-2 rounded-xl border border-dark-700 bg-dark-800 p-8 text-slate-400">
                <svg className="h-5 w-5 animate-spin text-primary-500" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Loading sessions...
              </div>
            )}

            {!loadingSessions && sessions.length === 0 && (
              <div className="flex flex-col items-center gap-3 rounded-xl border border-dark-700 bg-dark-800 p-8 text-center">
                <HistoryIcon />
                <p className="text-slate-400">No sessions found yet</p>
                <p className="text-sm text-slate-500">Start a new conversation to create your first session</p>
                <button
                  onClick={() => navigate("/chat")}
                  className="mt-2 rounded-xl bg-gradient-to-r from-primary-600 to-primary-500 px-4 py-2 text-sm font-medium text-white shadow-glow transition hover:from-primary-500 hover:to-primary-400"
                >
                  Start Chatting
                </button>
              </div>
            )}

            {sessions.map((session, idx) => (
              <article
                key={session.session_id}
                className="group rounded-xl border border-dark-700 bg-dark-800 p-4 transition hover:border-primary-500/30 hover:bg-dark-700/50 animate-slideIn"
                style={{ animationDelay: `${idx * 50}ms` }}
              >
                <div className="flex items-center justify-between gap-4">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-dark-700 text-slate-400 group-hover:bg-primary-500/20 group-hover:text-primary-400 transition">
                      <ChatIcon />
                    </div>
                    <div className="min-w-0">
                      <h3 className="font-mono text-sm font-medium text-white truncate">
                        {session.session_id}
                      </h3>
                      <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                        <span>{formatDate(session.created_at)}</span>
                        <span className="flex items-center gap-1">
                          <svg className="h-3 w-3" fill="currentColor" viewBox="0 0 24 24">
                            <path d="M20 2H4c-1.1 0-1.99.9-1.99 2L2 22l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-2 12H6v-2h12v2zm0-3H6V9h12v2zm0-3H6V6h12v2z" />
                          </svg>
                          {session.message_count} messages
                        </span>
                        {session.is_active && (
                          <span className="flex items-center gap-1 text-emerald-400">
                            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                            Active
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => navigate(`/chat?session=${encodeURIComponent(session.session_id)}`)}
                    className="flex shrink-0 items-center gap-2 rounded-xl border border-dark-600 bg-dark-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-primary-500/50 hover:bg-primary-500/10 hover:text-white"
                  >
                    Continue
                    <ArrowIcon />
                  </button>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
