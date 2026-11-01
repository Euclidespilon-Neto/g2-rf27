import { apiRequest } from "./client";

export interface Notification {
  id: string;
  text: string;
  detail: string;
  href: string;
}

export function listNotifications(): Promise<Notification[]> {
  return apiRequest<Notification[]>("/notifications/", {}, { authenticated: true });
}
