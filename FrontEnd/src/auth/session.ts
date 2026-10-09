export const AUTH_SESSION_KEY = "culture-os.auth.session.v1";

export interface AuthTokenResponse {
  access_token: string;
  token_type?: string;
}

export interface AuthSession {
  accessToken: string;
  tokenType: string;
  expiresAt: number | null;
}

export interface SessionStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

function browserSessionStorage(): SessionStorage | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

function decodeJwtPayload(token: string): Record<string, unknown> | null {
  const parts = token.split(".");
  if (parts.length !== 3) {
    return null;
  }

  try {
    const normalized = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
    return JSON.parse(atob(padded)) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getTokenExpiration(token: string): number | null {
  const payload = decodeJwtPayload(token);
  return typeof payload?.exp === "number" ? payload.exp * 1000 : null;
}

export function isSessionValid(
  session: AuthSession | null,
  now = Date.now(),
): session is AuthSession {
  if (!session?.accessToken.trim()) {
    return false;
  }

  return session.expiresAt === null || session.expiresAt > now;
}

export function createSession(
  response: AuthTokenResponse,
  now = Date.now(),
): AuthSession {
  const accessToken = response.access_token.trim();
  if (!accessToken) {
    throw new Error("A API não retornou um token de acesso válido.");
  }

  const session: AuthSession = {
    accessToken,
    tokenType: response.token_type?.trim() || "bearer",
    expiresAt: getTokenExpiration(accessToken),
  };

  if (!isSessionValid(session, now)) {
    throw new Error("A API retornou uma sessão expirada.");
  }

  return session;
}

export function readStoredSession(
  storage: SessionStorage | null = browserSessionStorage(),
  now = Date.now(),
): AuthSession | null {
  if (!storage) {
    return null;
  }

  try {
    const serialized = storage.getItem(AUTH_SESSION_KEY);
    if (!serialized) {
      return null;
    }

    const session = JSON.parse(serialized) as AuthSession;
    if (!isSessionValid(session, now)) {
      storage.removeItem(AUTH_SESSION_KEY);
      return null;
    }

    return session;
  } catch {
    storage.removeItem(AUTH_SESSION_KEY);
    return null;
  }
}

export function storeSession(
  session: AuthSession,
  storage: SessionStorage | null = browserSessionStorage(),
): void {
  storage?.setItem(AUTH_SESSION_KEY, JSON.stringify(session));
}

export function clearStoredSession(
  storage: SessionStorage | null = browserSessionStorage(),
): void {
  storage?.removeItem(AUTH_SESSION_KEY);
}
