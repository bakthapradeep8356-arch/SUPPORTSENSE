import axios, { AxiosError } from "axios";
import type { ApiError } from "../types/api";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 240000, // 4 minutes for AI responses
  headers: {
    "Content-Type": "application/json"
  }
});

// Request interceptor - add auth token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("supportsense_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor - handle common errors
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    // Handle network errors
    if (!error.response) {
      if (error.code === "ECONNABORTED") {
        error.message = "Request timed out. The AI is taking longer than expected.";
      } else if (error.message === "Network Error") {
        error.message = "Unable to connect to the server. Please check your connection.";
      }
    }
    return Promise.reject(error);
  }
);

export function parseApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>;
    const status = axiosError.response?.status;
    const payload = axiosError.response?.data;

    // Check for server-provided error messages first
    if (payload?.error) {
      return payload.error;
    }
    if (payload?.response) {
      return payload.response;
    }

    // Handle specific HTTP status codes
    switch (status) {
      case 400:
        return "Invalid request. Please check your input.";
      case 401:
        return "Session expired. Please log in again.";
      case 403:
        return "Access denied. You don't have permission.";
      case 404:
        return "Resource not found.";
      case 429:
        return "Too many requests. Please wait a moment.";
      case 500:
        return "Server error. Please try again.";
      case 502:
      case 503:
      case 504:
        return "Service temporarily unavailable. Please try again.";
      default:
        break;
    }

    // Use axios error message as fallback
    if (axiosError.message) {
      return axiosError.message;
    }

    return "Request failed. Please try again.";
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "An unexpected error occurred.";
}
