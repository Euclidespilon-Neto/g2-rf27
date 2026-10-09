export const AUTH_INVALIDATED_EVENT = "culture-os:auth-invalidated";

export function notifyInvalidSession(): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(AUTH_INVALIDATED_EVENT));
  }
}
