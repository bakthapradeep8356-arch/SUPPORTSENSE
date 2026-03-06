import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import ChatBubble from "../components/ChatBubble";
import Sidebar from "../components/Sidebar";
import { useChatStore } from "../store/chatStore";
import { useUiStore } from "../store/uiStore";

// Icons as SVG components for better performance
const SendIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
  </svg>
);

const SparklesIcon = () => (
  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
  </svg>
);

const PlusIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
  </svg>
);

// Typing indicator component
function TypingIndicator() {
  return (
    <div className="flex items-start gap-3 animate-fadeIn">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow">
        <SparklesIcon />
      </div>
      <div className="rounded-2xl rounded-tl-sm bg-dark-800 px-4 py-3 shadow-soft">
        <div className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-primary-400 typing-dot" />
          <span className="h-2 w-2 rounded-full bg-primary-400 typing-dot" />
          <span className="h-2 w-2 rounded-full bg-primary-400 typing-dot" />
        </div>
      </div>
    </div>
  );
}

// Empty state component
function EmptyState() {
  return (
    <div className="flex flex-1 items-center justify-center px-4">
      <div className="w-full max-w-2xl animate-floatIn text-center">
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow-lg">
          <SparklesIcon />
        </div>
        <h2 className="font-display text-2xl font-bold text-white">
          How can I help you today?
        </h2>
        <p className="mt-3 text-slate-400">
          Ask about refunds, delivery status, billing issues, or any other support questions.
        </p>
        
        {/* Quick action chips */}
        <div className="mt-8 flex flex-wrap justify-center gap-2">
          {[
            "Track my order",
            "Request a refund",
            "Billing question",
            "Account help"
          ].map((suggestion) => (
            <button
              key={suggestion}
              type="button"
              className="rounded-full border border-dark-600 bg-dark-800/50 px-4 py-2 text-sm text-slate-300 transition hover:border-primary-500/50 hover:bg-dark-700 hover:text-white"
            >
              {suggestion}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function ChatPage() {
  const [input, setInput] = useState("");
  const [params] = useSearchParams();
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const messages = useChatStore((state) => state.messages);
  const sending = useChatStore((state) => state.sending);
  const currentSessionId = useChatStore((state) => state.currentSessionId);
  const setCurrentSession = useChatStore((state) => state.setCurrentSession);
  const clearConversation = useChatStore((state) => state.clearConversation);
  const sendMessage = useChatStore((state) => state.sendMessage);
  const fetchHistory = useChatStore((state) => state.fetchHistory);

  const pushToast = useUiStore((state) => state.pushToast);

  const sessionFromUrl = params.get("session");

  useEffect(() => {
    if (!sessionFromUrl) {
      return;
    }

    setCurrentSession(sessionFromUrl);
    fetchHistory(sessionFromUrl).catch((error) => {
      pushToast(error instanceof Error ? error.message : "Unable to load session", "error");
    });
  }, [fetchHistory, pushToast, sessionFromUrl, setCurrentSession]);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTo({
        top: listRef.current.scrollHeight,
        behavior: "smooth"
      });
    }
  }, [messages, sending]);

  // Auto-resize textarea
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
      inputRef.current.style.height = `${Math.min(inputRef.current.scrollHeight, 200)}px`;
    }
  }, [input]);

  const title = useMemo(
    () => (currentSessionId ? `Session: ${currentSessionId.slice(0, 12)}...` : "New Conversation"),
    [currentSessionId]
  );

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!input.trim() || sending) {
      return;
    }

    const text = input.trim();
    setInput("");
    
    // Reset textarea height
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
    }

    try {
      await sendMessage(text);
    } catch (error) {
      pushToast(error instanceof Error ? error.message : "Failed to send message", "error");
    }
  };

  // Handle Enter key (Shift+Enter for new line)
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submit(e as unknown as FormEvent);
    }
  };

  const handleNewChat = () => {
    clearConversation();
    pushToast("Started new conversation", "success");
  };

  return (
    <main className="flex h-screen overflow-hidden bg-dark-900">
      <Sidebar />

      <section className="flex flex-1 flex-col">
        {/* Header */}
        <header className="shrink-0 border-b border-dark-700 bg-dark-900/95 px-6 py-4 backdrop-blur-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 shadow-glow">
                <SparklesIcon />
              </div>
              <div>
                <h2 className="font-display text-lg font-semibold text-white">Support Copilot</h2>
                <p className="text-xs text-slate-400">{title}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleNewChat}
              className="flex items-center gap-2 rounded-xl border border-dark-600 bg-dark-800 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-primary-500/50 hover:bg-dark-700 hover:text-white"
            >
              <PlusIcon />
              New Chat
            </button>
          </div>
        </header>

        {/* Chat messages area */}
        <div 
          ref={listRef} 
          className="flex-1 overflow-y-auto px-4 py-6 md:px-8"
        >
          {messages.length === 0 ? (
            <EmptyState />
          ) : (
            <div className="mx-auto max-w-3xl space-y-6">
              {messages.map((message, index) => (
                <ChatBubble 
                  key={message.id} 
                  message={message}
                  isLatest={index === messages.length - 1}
                />
              ))}
              
              {sending && <TypingIndicator />}
            </div>
          )}
        </div>

        {/* Input area */}
        <div className="shrink-0 border-t border-dark-700 bg-dark-900/95 p-4 backdrop-blur-sm md:px-8">
          <form onSubmit={submit} className="mx-auto max-w-3xl">
            <div className="relative flex items-end gap-3 rounded-2xl border border-dark-600 bg-dark-800 p-2 transition focus-within:border-primary-500/50 focus-within:shadow-glow">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Describe your support issue..."
                rows={1}
                disabled={sending}
                className="max-h-[200px] min-h-[44px] flex-1 resize-none bg-transparent px-3 py-2 text-sm text-white placeholder-slate-500 outline-none disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={sending || !input.trim()}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-r from-primary-600 to-primary-500 text-white shadow-glow transition hover:from-primary-500 hover:to-primary-400 disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none"
              >
                <SendIcon />
              </button>
            </div>
            <p className="mt-2 text-center text-xs text-slate-500">
              Press Enter to send, Shift+Enter for new line
            </p>
          </form>
        </div>
      </section>
    </main>
  );
}
