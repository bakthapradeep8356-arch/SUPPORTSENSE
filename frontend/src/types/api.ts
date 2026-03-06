export type UrgencyLevel = "HIGH" | "MEDIUM" | "LOW";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
}

export interface AuthUser {
  user_id: string;
  username: string;
  email: string;
  created_at?: string;
}

export interface AuthResponse {
  success: boolean;
  token?: string;
  user?: AuthUser;
  error?: string;
}

export interface TicketAnalysis {
  classification_confidence?: string;
  urgency_score?: number;
  requires_immediate_attention?: boolean;
  urgency_factors?: Record<string, number>;
  sentiment_detected?: boolean;
  escalation_risk?: boolean;
}

export interface ChatResponse {
  success: boolean;
  session_id?: string;
  category?: string;
  urgency?: UrgencyLevel;
  summary?: string;
  draft_reply?: string;
  response?: string;
  routing?: string;
  confidence?: string;
  requires_clarification?: boolean;
  clarification_prompt?: string;
  ticket_analysis?: TicketAnalysis;
  ticket_created?: boolean;
  ticket_id?: string;
  explicit_ticket_request?: boolean;
  error?: string;
}

export interface SessionRecord {
  session_id: string;
  created_at: string;
  is_active: boolean;
  message_count: number;
}

export interface SessionListResponse {
  success: boolean;
  sessions: SessionRecord[];
  count: number;
}

export interface HistoryMessage {
  message_id?: string;
  session_id?: string;
  role: "user" | "assistant";
  content: string;
  category?: string;
  urgency?: UrgencyLevel;
  confidence?: string;
  created_at?: string;
}

export interface HistoryResponse {
  success: boolean;
  history: HistoryMessage[];
  count: number;
}

export interface TicketItem {
  ticket_id: string;
  user_id: string;
  session_id: string;
  category: string;
  urgency: UrgencyLevel;
  summary: string;
  status: string;
  assigned_team: string;
  created_at: string;
  resolved_at?: string;
  confidence?: string;
}

export interface TicketListResponse {
  success: boolean;
  tickets: TicketItem[];
  count: number;
}

export interface ApiError {
  success?: boolean;
  error?: string;
  response?: string;
}
