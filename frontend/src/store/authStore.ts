import { create } from "zustand";
import { api } from "../api/endpoints";
import { parseApiError } from "../api/apiClient";
import type { AuthUser } from "../types/api";

const TOKEN_KEY = "supportsense_token";

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  loading: boolean;
  setToken: (token: string | null) => void;
  hydrate: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  signup: (username: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem(TOKEN_KEY),
  user: null,
  loading: false,

  setToken: (token) => {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
    set({ token });
  },

  hydrate: async () => {
    const token = get().token;
    if (!token) {
      set({ user: null });
      return;
    }

    try {
      const result = await api.me();
      if (result.success && result.user) {
        set({ user: result.user as AuthUser });
      }
    } catch {
      get().setToken(null);
      set({ user: null });
    }
  },

  login: async (email, password) => {
    set({ loading: true });
    try {
      const result = await api.login({ email, password });
      if (!result.success || !result.token || !result.user) {
        throw new Error(result.error || "Login failed");
      }
      get().setToken(result.token);
      set({ user: result.user, loading: false });
    } catch (error) {
      set({ loading: false });
      throw new Error(parseApiError(error));
    }
  },

  signup: async (username, email, password) => {
    set({ loading: true });
    try {
      const result = await api.signup({ username, email, password });
      if (!result.success || !result.token || !result.user) {
        throw new Error(result.error || "Signup failed");
      }
      get().setToken(result.token);
      set({ user: result.user, loading: false });
    } catch (error) {
      set({ loading: false });
      throw new Error(parseApiError(error));
    }
  },

  logout: async () => {
    set({ loading: true });
    try {
      await api.logout();
    } catch {
      // Always clear local auth state on logout.
    } finally {
      get().setToken(null);
      set({ user: null, loading: false });
    }
  }
}));
