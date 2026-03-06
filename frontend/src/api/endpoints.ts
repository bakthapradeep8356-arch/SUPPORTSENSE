import { apiClient } from "./apiClient";
import type {
  AuthResponse,
  ChatResponse,
  HealthResponse,
  HistoryResponse,
  SessionListResponse,
  TicketListResponse
} from "../types/api";

export const api = {
  healthCheck: async () => {
    const { data } = await apiClient.get<HealthResponse>("/api/health");
    return data;
  },

  signup: async (payload: { username: string; email: string; password: string }) => {
    const { data } = await apiClient.post<AuthResponse>("/api/signup", payload);
    return data;
  },

  login: async (payload: { email: string; password: string }) => {
    const { data } = await apiClient.post<AuthResponse>("/api/login", payload);
    return data;
  },

  logout: async () => {
    const { data } = await apiClient.post<{ success: boolean; message?: string }>("/api/logout");
    return data;
  },

  me: async () => {
    const { data } = await apiClient.get<{ success: boolean; user: AuthResponse["user"] }>("/api/me");
    return data;
  },

  chat: async (payload: { input: string; session_id?: string; structured?: boolean }) => {
    const { data } = await apiClient.post<ChatResponse>("/api/chat", payload);
    return data;
  },

  sessions: async () => {
    const { data } = await apiClient.get<SessionListResponse>("/api/chat/sessions");
    return data;
  },

  history: async (sessionId: string) => {
    const { data } = await apiClient.get<HistoryResponse>("/api/chat/history", {
      params: { session_id: sessionId }
    });
    return data;
  },

  tickets: async (userId?: string) => {
    const { data } = await apiClient.get<TicketListResponse>("/api/tickets", {
      params: userId ? { user_id: userId } : undefined
    });
    return data;
  }
};
