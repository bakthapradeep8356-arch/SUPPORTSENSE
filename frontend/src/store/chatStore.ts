import { create } from "zustand";
import { api } from "../api/endpoints";
import { parseApiError } from "../api/apiClient";
import type { ChatResponse, HistoryMessage, SessionRecord, TicketItem } from "../types/api";
import { useAuthStore } from "./authStore";

export interface ConversationMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  payload?: ChatResponse;
}

interface ChatState {
  currentSessionId: string | null;
  messages: ConversationMessage[];
  sessions: SessionRecord[];
  tickets: TicketItem[];
  sending: boolean;
  loadingSessions: boolean;
  loadingTickets: boolean;
  setCurrentSession: (id: string | null) => void;
  clearConversation: () => void;
  sendMessage: (text: string) => Promise<ChatResponse>;
  fetchSessions: () => Promise<void>;
  fetchHistory: (sessionId: string) => Promise<void>;
  fetchTickets: () => Promise<void>;
}

function fromHistory(item: HistoryMessage): ConversationMessage {
  return {
    id: item.message_id || `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    role: item.role,
    content: item.content,
    createdAt: item.created_at || new Date().toISOString()
  };
}

export const useChatStore = create<ChatState>((set, get) => ({
  currentSessionId: null,
  messages: [],
  sessions: [],
  tickets: [],
  sending: false,
  loadingSessions: false,
  loadingTickets: false,

  setCurrentSession: (id) => set({ currentSessionId: id }),

  clearConversation: () => set({ currentSessionId: null, messages: [] }),

  sendMessage: async (text) => {
    const userMessage: ConversationMessage = {
      id: `u_${Date.now()}`,
      role: "user",
      content: text,
      createdAt: new Date().toISOString()
    };

    set((state) => ({ sending: true, messages: [...state.messages, userMessage] }));

    try {
      const response = await api.chat({
        input: text,
        session_id: get().currentSessionId || undefined,
        structured: true
      });

      const assistantText =
        response.draft_reply || response.response || response.error || "I could not generate a reply.";

      const assistantMessage: ConversationMessage = {
        id: `a_${Date.now()}`,
        role: "assistant",
        content: assistantText,
        createdAt: new Date().toISOString(),
        payload: response
      };

      set((state) => ({
        sending: false,
        currentSessionId: response.session_id || state.currentSessionId,
        messages: [...state.messages, assistantMessage]
      }));

      // Auto-refresh tickets when a ticket is created
      if (response.ticket_created) {
        get().fetchTickets().catch(() => {});
      }

      return response;
    } catch (error) {
      set({ sending: false });
      throw new Error(parseApiError(error));
    }
  },

  fetchSessions: async () => {
    set({ loadingSessions: true });
    try {
      const response = await api.sessions();
      set({ sessions: response.sessions || [], loadingSessions: false });
    } catch (error) {
      set({ loadingSessions: false });
      throw new Error(parseApiError(error));
    }
  },

  fetchHistory: async (sessionId) => {
    try {
      const response = await api.history(sessionId);
      const messages = (response.history || []).map(fromHistory);
      set({ currentSessionId: sessionId, messages });
    } catch (error) {
      throw new Error(parseApiError(error));
    }
  },

  fetchTickets: async () => {
    set({ loadingTickets: true });
    try {
      const userId = useAuthStore.getState().user?.user_id;
      const response = await api.tickets(userId);
      set({ tickets: response.tickets || [], loadingTickets: false });
    } catch (error) {
      set({ loadingTickets: false });
      throw new Error(parseApiError(error));
    }
  }
}));
