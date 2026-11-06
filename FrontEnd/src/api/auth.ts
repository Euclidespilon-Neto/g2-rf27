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

export function requestPasswordReset(email: string) {
  return apiRequest<{ message: string }>("/auth/password-reset/request", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function confirmPasswordReset(token: string, password: string, confirmPassword: string) {
  return apiRequest<{ message: string }>("/auth/password-reset/confirm", {
    method: "POST",
    body: JSON.stringify({ token, password, confirm_password: confirmPassword }),
  });
}
