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
