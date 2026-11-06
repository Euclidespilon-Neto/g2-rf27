import { apiDownload, apiRequest } from "./client";

export function loadMyPhoto(): Promise<Blob> {
  return apiDownload("/profile/photo");
}

export function uploadMyPhoto(file: File): Promise<void> {
  const form = new FormData();
  form.append("photo", file);
  return apiRequest<void>("/profile/photo", { method: "PUT", body: form }, { authenticated: true });
}

export function deleteMyPhoto(): Promise<void> {
  return apiRequest<void>("/profile/photo", { method: "DELETE" }, { authenticated: true });
}
