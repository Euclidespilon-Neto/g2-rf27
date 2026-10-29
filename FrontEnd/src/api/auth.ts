import type { AuthTokenResponse } from "../auth/session";
import { apiRequest } from "./client";

interface CurrentUserResponse {
  message: string;
  user: {
    user_id: string;
    email: string;
    role: string;
    sub: string;
  };
}

export function authenticate(email: string, password: string) {
  return apiRequest<AuthTokenResponse>("/auth/login/json", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function getCurrentUser() {
  return apiRequest<CurrentUserResponse>("/me", {}, { authenticated: true });
}
