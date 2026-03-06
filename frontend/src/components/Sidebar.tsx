import { useEffect } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuthStore } from "../store/authStore";
import { useChatStore } from "../store/chatStore";
import { useUiStore } from "../store/uiStore";

// Icons
const ChatIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
  </svg>
);

const HistoryIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

const TicketIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" />
  </svg>
);

const LogoutIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
  </svg>
);

const SparklesIcon = () => (
  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
  </svg>
);

const urgencyColors: Record<string, string> = {
  HIGH: "bg-red-500",
  MEDIUM: "bg-amber-500",
  LOW: "bg-emerald-500"
};

export default function Sidebar() {
  const navigate = useNavigate();
  const location = useLocation();
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const clearConversation = useChatStore((state) => state.clearConversation);
  const tickets = useChatStore((state) => state.tickets);
  const fetchTickets = useChatStore((state) => state.fetchTickets);
  const pushToast = useUiStore((state) => state.pushToast);

  // Fetch tickets on mount
  useEffect(() => {
    fetchTickets().catch(() => {
      // Silently fail - tickets will just not show
    });
  }, [fetchTickets]);

  const go = (path: string) => navigate(path);

  const handleLogout = async () => {
    await logout();
    clearConversation();
    pushToast("Logged out successfully", "success");
    navigate("/login");
  };

  const navItems = [
    { label: "New Chat", path: "/chat", icon: ChatIcon },
    { label: "Session History", path: "/sessions", icon: HistoryIcon },
    { label: "Tickets", path: "/tickets", icon: TicketIcon }
  ];

  // Get recent tickets (last 3)
  const recentTickets = tickets.slice(0, 3);

  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-dark-700 bg-dark-900">
      {/* Logo header */}
      <div className="border-b border-dark-700 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow">
            <SparklesIcon />
          </div>
          <div>
            <h1 className="font-display text-lg font-bold text-white">SupportSense</h1>
            <p className="text-xs text-slate-400">AI Copilot</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto p-4">
        <div className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <button
                key={item.path}
                type="button"
                onClick={() => go(item.path)}
                className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-primary-600/20 text-primary-400"
                    : "text-slate-400 hover:bg-dark-800 hover:text-white"
                }`}
              >
                <Icon />
                {item.label}
                {item.path === "/tickets" && tickets.length > 0 && (
                  <span className="ml-auto flex h-5 min-w-[20px] items-center justify-center rounded-full bg-primary-600 px-1.5 text-xs font-semibold text-white">
                    {tickets.length}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Recent Tickets Section */}
        {recentTickets.length > 0 && (
          <div className="mt-6">
            <h3 className="mb-2 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Recent Tickets
            </h3>
            <div className="space-y-2">
              {recentTickets.map((ticket) => (
                <button
                  key={ticket.ticket_id}
                  type="button"
                  onClick={() => go("/tickets")}
                  className="group w-full rounded-xl border border-dark-700 bg-dark-800/50 p-3 text-left transition hover:border-dark-600 hover:bg-dark-800"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-400">
                      {ticket.ticket_id}
                    </span>
                    <div className={`h-2 w-2 rounded-full ${urgencyColors[ticket.urgency] || "bg-slate-500"}`} />
                  </div>
                  <p className="mt-1 truncate text-sm text-slate-300">
                    {ticket.summary.slice(0, 40)}...
                  </p>
                  <div className="mt-2 flex items-center justify-between">
                    <span className="rounded-full bg-dark-700 px-2 py-0.5 text-xs text-slate-400">
                      {ticket.category}
                    </span>
                    <span className="text-xs text-slate-500">{ticket.status}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
      </nav>

      {/* User section & logout */}
      <div className="border-t border-dark-700 p-4">
        {user && (
          <div className="mb-3 flex items-center gap-3 rounded-xl bg-dark-800/50 p-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-slate-600 to-slate-700 text-sm font-semibold text-white">
              {user.username?.charAt(0).toUpperCase() || "U"}
            </div>
            <div className="flex-1 overflow-hidden">
              <p className="truncate text-sm font-medium text-white">{user.username}</p>
              <p className="truncate text-xs text-slate-400">{user.email}</p>
            </div>
          </div>
        )}
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-2.5 text-sm font-medium text-red-400 transition hover:bg-red-500/20"
        >
          <LogoutIcon />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
