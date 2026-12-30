import { create } from "zustand";
import Cookies from "js-cookie";
import type { UserResponse } from "@/lib/types";

function getStoredToken(): string | null {
  const cookieToken = Cookies.get("access_token");
  if (cookieToken) return cookieToken;
  if (typeof window !== "undefined") {
    return localStorage.getItem("access_token");
  }
  return null;
}

interface AuthState {
  user: UserResponse | null;
  token: string | null;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: (token: string) => void;
  logout: () => void;
  setUser: (user: UserResponse) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: getStoredToken(),
  isAuthenticated: !!getStoredToken(),
  isAdmin: false,

  login: (token: string) => {
    Cookies.set("access_token", token, { expires: 7, sameSite: "lax" });
    if (typeof window !== "undefined") {
      localStorage.setItem("access_token", token);
    }
    set({ token, isAuthenticated: true });
  },

  logout: () => {
    Cookies.remove("access_token");
    if (typeof window !== "undefined") {
      localStorage.removeItem("access_token");
    }
    set({ user: null, token: null, isAuthenticated: false, isAdmin: false });
  },

  setUser: (user: UserResponse) => {
    set({ user, isAdmin: user.role === "admin" });
  },
}));
