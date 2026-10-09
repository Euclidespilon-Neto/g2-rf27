import { createContext } from "react";

import type { AuthSession, AuthTokenResponse } from "./session";

export interface AuthContextValue {
  session: AuthSession | null;
  isAuthenticated: boolean;
  signIn(response: AuthTokenResponse): void;
  signOut(): void;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);
