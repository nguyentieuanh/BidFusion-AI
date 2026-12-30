"use client";

import { useEffect } from "react";
import { useAuthStore } from "@/stores/auth-store";
import apiClient from "@/lib/api-client";
import type { UserResponse } from "@/lib/types";

export function useAuth() {
  const { user, token, isAuthenticated, isAdmin, login, logout, setUser } =
    useAuthStore();

  useEffect(() => {
    if (token && !user) {
      apiClient
        .get<UserResponse>("/auth/me")
        .then((res) => {
          setUser(res.data);
        })
        .catch(() => {
          logout();
        });
    }
  }, [token, user, setUser, logout]);

  return { user, token, isAuthenticated, isAdmin, login, logout, setUser };
}
