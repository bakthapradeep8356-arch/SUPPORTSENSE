import { memo, useState } from "react";
import type { ConversationMessage } from "../store/chatStore";
import InsightPanel from "./InsightPanel";

interface ChatBubbleProps {
  message: ConversationMessage;
  isLatest?: boolean;
}

// Icons
const UserIcon = () => (
  <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24">
    <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
  </svg>
);

const SparklesIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
  </svg>
);

const CopyIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3" />
  </svg>
);

const CheckIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
  </svg>
);

// Format timestamp
function formatTime(dateStr: string): string {
  try {
    const date = new Date(dateStr);
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

// Simple markdown-like rendering (bold, italic, code)
function renderText(text: string): string {
  return text
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/`(.*?)`/g, '<code class="rounded bg-dark-700 px-1 py-0.5 text-primary-300">$1</code>');
}

const ChatBubble = memo(function ChatBubble({ message, isLatest }: ChatBubbleProps) {
  const isUser = message.role === "user";
  const payload = message.payload;
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error("Failed to copy:", error);
    }
  };

  return (
    <div 
      className={`flex ${isUser ? "justify-end" : "justify-start"} ${isLatest ? "animate-slideUp" : ""}`}
    >
      <div className={`group flex max-w-[85%] gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}>
        {/* Avatar */}
        <div 
          className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
            isUser 
              ? "bg-gradient-to-br from-slate-600 to-slate-700" 
              : "bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow"
          }`}
        >
          {isUser ? <UserIcon /> : <SparklesIcon />}
        </div>

        {/* Message content */}
        <div className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}>
          {/* Main bubble */}
          <div
            className={`relative rounded-2xl px-4 py-3 text-sm leading-relaxed ${
              isUser
                ? "rounded-tr-sm bg-gradient-to-r from-primary-600 to-primary-500 text-white shadow-glow"
                : "rounded-tl-sm border border-dark-600 bg-dark-800 text-slate-200"
            }`}
          >
            {/* Message text with simple formatting */}
            <div 
              className="whitespace-pre-wrap"
              dangerouslySetInnerHTML={{ __html: renderText(message.content) }}
            />

            {/* Copy button (AI messages only) */}
            {!isUser && (
              <button
                onClick={handleCopy}
                className="absolute -bottom-8 right-0 flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-slate-500 opacity-0 transition group-hover:opacity-100 hover:text-slate-300"
              >
                {copied ? <CheckIcon /> : <CopyIcon />}
                {copied ? "Copied" : "Copy"}
              </button>
            )}
          </div>

          {/* Timestamp */}
          <span className={`mt-1 text-xs text-slate-500 ${isUser ? "text-right" : "text-left"}`}>
            {formatTime(message.createdAt)}
          </span>

          {/* AI response extras */}
          {!isUser && payload && (
            <div className="mt-3 w-full space-y-3">
              {/* Insight panel */}
              <InsightPanel
                category={payload.category}
                urgency={payload.urgency}
                routing={payload.routing}
                confidence={payload.confidence}
              />

              {/* Clarification notice */}
              {payload.requires_clarification && (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-sm">
                  <div className="flex items-center gap-2 font-medium text-amber-400">
                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    More information needed
                  </div>
                  <p className="mt-1 text-slate-400">
                    {payload.clarification_prompt || "Please provide more details about your issue."}
                  </p>
                </div>
              )}

              {/* Ticket created notice */}
              {payload.ticket_created && payload.ticket_id && (
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm animate-slideIn">
                  <div className="flex items-center gap-2 font-medium text-emerald-400">
                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    Support Ticket Created
                  </div>
                  <p className="mt-1 text-slate-300">
                    Ticket ID: <span className="font-mono text-emerald-300">{payload.ticket_id}</span>
                  </p>
                  <p className="mt-1 text-slate-400 text-xs">
                    Assigned to: {payload.routing || "Support Team"}
                  </p>
                </div>
              )}

              {/* High priority attention notice */}
              {payload.ticket_analysis?.requires_immediate_attention && !payload.ticket_created && (
                <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-sm">
                  <div className="flex items-center gap-2 font-medium text-red-400">
                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                    </svg>
                    High Priority Issue
                  </div>
                  <p className="mt-1 text-slate-400">
                    This issue has been flagged for urgent attention.
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
});

export default ChatBubble;
