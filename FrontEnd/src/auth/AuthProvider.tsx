import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { AuthContext } from "./auth-context";
import { AUTH_INVALIDATED_EVENT } from "./events";
import {
  clearStoredSession,
  createSession,
  isSessionValid,
  readStoredSession,
  storeSession,
} from "./session";
import type { AuthSession, AuthTokenResponse } from "./session";

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [session, setSession] = useState<AuthSession | null>(() =>
    readStoredSession(),
  );

  const signOut = useCallback(() => {
    clearStoredSession();
    setSession(null);
  }, []);

  const signIn = useCallback((response: AuthTokenResponse) => {
    const nextSession = createSession(response);
    storeSession(nextSession);
    setSession(nextSession);
  }, []);

  useEffect(() => {
    window.addEventListener(AUTH_INVALIDATED_EVENT, signOut);
    return () => window.removeEventListener(AUTH_INVALIDATED_EVENT, signOut);
  }, [signOut]);

  const value = useMemo(
    () => ({
      session,
      isAuthenticated: isSessionValid(session),
      signIn,
      signOut,
    }),
    [session, signIn, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
