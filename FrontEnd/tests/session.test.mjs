import assert from "node:assert/strict";
import test from "node:test";

import {
  AUTH_SESSION_KEY,
  clearStoredSession,
  createSession,
  isSessionValid,
  readStoredSession,
  storeSession,
} from "../src/auth/session.ts";

class MemoryStorage {
  #values = new Map();

  getItem(key) {
    return this.#values.get(key) ?? null;
  }

  setItem(key, value) {
    this.#values.set(key, value);
  }

  removeItem(key) {
    this.#values.delete(key);
  }
}

function tokenWithExpiration(expirationInSeconds) {
  const encode = (value) =>
    Buffer.from(JSON.stringify(value)).toString("base64url");
  return `${encode({ alg: "none" })}.${encode({ exp: expirationInSeconds })}.signature`;
}

test("cria e persiste uma sessão válida", () => {
  const now = 1_800_000_000_000;
  const storage = new MemoryStorage();
  const session = createSession(
    {
      access_token: tokenWithExpiration(now / 1000 + 60),
      token_type: "bearer",
    },
    now,
  );

  storeSession(session, storage);

  assert.equal(isSessionValid(readStoredSession(storage, now), now), true);
  assert.equal(JSON.parse(storage.getItem(AUTH_SESSION_KEY)).accessToken, session.accessToken);
});

test("remove a sessão armazenada quando o token expira", () => {
  const now = 1_800_000_000_000;
  const storage = new MemoryStorage();
  storage.setItem(
    AUTH_SESSION_KEY,
    JSON.stringify({
      accessToken: tokenWithExpiration(now / 1000 - 1),
      tokenType: "bearer",
      expiresAt: now - 1_000,
    }),
  );

  assert.equal(readStoredSession(storage, now), null);
  assert.equal(storage.getItem(AUTH_SESSION_KEY), null);
});

test("limpa explicitamente a sessão", () => {
  const storage = new MemoryStorage();
  storage.setItem(AUTH_SESSION_KEY, "session");

  clearStoredSession(storage);

  assert.equal(storage.getItem(AUTH_SESSION_KEY), null);
});
