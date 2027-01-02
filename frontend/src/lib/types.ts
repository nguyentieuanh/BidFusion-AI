export type UserRole = "admin" | "member";
export type UserStatus = "waiting" | "active" | "deactive";

export interface UserResponse {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  status: UserStatus;
  company_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name: string;
}

export interface PaginatedParams {
  page?: number;
  page_size?: number;
}

/** Khớp với SuggestionResponse trong backend/app/api/v1/capability_suggestions.py */
export interface CapabilitySuggestion {
  id: string;
  company_id: string;
  capability_type: string;
  status: "pending" | "approved" | "rejected";
  suggested_data: Record<string, unknown>;
  summary: string;
  confidence: number;
  source_activity_id: string | null;
  source_tender_id: string | null;
  source_event_id: string | null;
  evidence_text: string | null;
  document_type: string | null;
  approved_capability_id: string | null;
  reviewed_by: string | null;
  review_note: string | null;
  created_at: string;
  updated_at: string;
}
