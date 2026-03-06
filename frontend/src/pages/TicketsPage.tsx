import { useEffect } from "react";
import Sidebar from "../components/Sidebar";
import { useChatStore } from "../store/chatStore";
import { useUiStore } from "../store/uiStore";

const urgencyStyles: Record<string, { bg: string; text: string; dot: string }> = {
  HIGH: { bg: "bg-red-500/10", text: "text-red-400", dot: "bg-red-500" },
  MEDIUM: { bg: "bg-amber-500/10", text: "text-amber-400", dot: "bg-amber-500" },
  LOW: { bg: "bg-emerald-500/10", text: "text-emerald-400", dot: "bg-emerald-500" }
};

const statusStyles: Record<string, string> = {
  OPEN: "bg-primary-500/10 text-primary-400",
  "IN_PROGRESS": "bg-amber-500/10 text-amber-400",
  RESOLVED: "bg-emerald-500/10 text-emerald-400",
  CLOSED: "bg-slate-500/10 text-slate-400"
};

const TicketIcon = () => (
  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" />
  </svg>
);

export default function TicketsPage() {
  const tickets = useChatStore((state) => state.tickets);
  const loadingTickets = useChatStore((state) => state.loadingTickets);
  const fetchTickets = useChatStore((state) => state.fetchTickets);
  const pushToast = useUiStore((state) => state.pushToast);

  useEffect(() => {
    fetchTickets().catch((error) => {
      pushToast(error instanceof Error ? error.message : "Unable to load tickets", "error");
    });
  }, [fetchTickets, pushToast]);

  return (
    <main className="flex h-screen overflow-hidden bg-dark-900">
      <Sidebar />

      <section className="flex-1 overflow-y-auto p-6 md:p-8">
        <div className="mx-auto max-w-6xl">
          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow">
              <TicketIcon />
            </div>
            <div>
              <h2 className="font-display text-2xl font-bold text-white">Support Tickets</h2>
              <p className="text-sm text-slate-400">AI-analyzed tickets and routing decisions</p>
            </div>
          </div>

          {/* Stats row */}
          <div className="grid gap-4 mb-6 grid-cols-2 md:grid-cols-4">
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Total Tickets</p>
              <p className="text-2xl font-bold text-white">{tickets.length}</p>
            </div>
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">High Priority</p>
              <p className="text-2xl font-bold text-red-400">
                {tickets.filter((t) => t.urgency === "HIGH").length}
              </p>
            </div>
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Open</p>
              <p className="text-2xl font-bold text-primary-400">
                {tickets.filter((t) => t.status === "OPEN").length}
              </p>
            </div>
            <div className="rounded-xl border border-dark-700 bg-dark-800 p-4">
              <p className="text-sm text-slate-400">Resolved</p>
              <p className="text-2xl font-bold text-emerald-400">
                {tickets.filter((t) => t.status === "RESOLVED").length}
              </p>
            </div>
          </div>

          {/* Tickets table */}
          <div className="overflow-hidden rounded-xl border border-dark-700 bg-dark-800">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-dark-700">
                <thead className="bg-dark-700/50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Ticket ID
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Summary
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Category
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Urgency
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Assigned To
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Status
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-700">
                  {loadingTickets && (
                    <tr>
                      <td className="px-4 py-8 text-center text-slate-400" colSpan={6}>
                        <div className="flex items-center justify-center gap-2">
                          <svg className="h-5 w-5 animate-spin text-primary-500" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                          </svg>
                          Loading tickets...
                        </div>
                      </td>
                    </tr>
                  )}

                  {!loadingTickets && tickets.length === 0 && (
                    <tr>
                      <td className="px-4 py-8 text-center text-slate-400" colSpan={6}>
                        <div className="flex flex-col items-center gap-2">
                          <TicketIcon />
                          <p>No tickets available yet</p>
                          <p className="text-sm text-slate-500">Tickets are created automatically for high/medium urgency issues</p>
                        </div>
                      </td>
                    </tr>
                  )}

                  {tickets.map((ticket, idx) => {
                    const urgency = urgencyStyles[ticket.urgency] || urgencyStyles.LOW;
                    const status = statusStyles[ticket.status] || statusStyles.OPEN;
                    return (
                      <tr 
                        key={ticket.ticket_id}
                        className="transition hover:bg-dark-700/30 animate-slideIn"
                        style={{ animationDelay: `${idx * 30}ms` }}
                      >
                        <td className="whitespace-nowrap px-4 py-4">
                          <span className="font-mono text-sm text-primary-400">{ticket.ticket_id}</span>
                        </td>
                        <td className="max-w-xs px-4 py-4">
                          <p className="truncate text-sm text-slate-200">{ticket.summary}</p>
                        </td>
                        <td className="whitespace-nowrap px-4 py-4">
                          <span className="rounded-lg bg-dark-700 px-2 py-1 text-xs font-medium text-slate-300">
                            {ticket.category}
                          </span>
                        </td>
                        <td className="whitespace-nowrap px-4 py-4">
                          <span className={`inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-semibold ${urgency.bg} ${urgency.text}`}>
                            <span className={`h-1.5 w-1.5 rounded-full ${urgency.dot}`} />
                            {ticket.urgency}
                          </span>
                        </td>
                        <td className="whitespace-nowrap px-4 py-4">
                          <span className="text-sm text-slate-300">{ticket.assigned_team}</span>
                        </td>
                        <td className="whitespace-nowrap px-4 py-4">
                          <span className={`rounded-lg px-2 py-1 text-xs font-medium ${status}`}>
                            {ticket.status}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
