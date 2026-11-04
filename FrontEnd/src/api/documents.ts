import { apiDownload, apiRequest } from "./client";

export interface DocumentItem {
  id: string;
  name: string;
  area_id: string;
  area_name: string;
  file_name: string;
  content_type: string;
  size_bytes: number;
  chunk_count: number;
  uploaded_by_id: string | null;
  created_at: string;
}

export interface DocumentUpload {
  name: string;
  areaId: string;
  file: File;
}

export const ACCEPTED_EXTENSIONS = [".docx", ".txt", ".md"];
export const MAX_FILE_BYTES = 10 * 1024 * 1024;

const DOCUMENTS = "/documents/";
const auth = { authenticated: true };

export function listDocuments(areaId?: string): Promise<DocumentItem[]> {
  const query = areaId ? `?area_id=${encodeURIComponent(areaId)}` : "";
  return apiRequest<DocumentItem[]>(`${DOCUMENTS}${query}`, {}, auth);
}

export function uploadDocument({ name, areaId, file }: DocumentUpload): Promise<DocumentItem> {
  const body = new FormData();
  body.append("name", name);
  body.append("area_id", areaId);
  body.append("file", file);
  return apiRequest<DocumentItem>(DOCUMENTS, { method: "POST", body }, auth);
}

export function deleteDocument(id: string): Promise<void> {
  return apiRequest<void>(`${DOCUMENTS}${id}`, { method: "DELETE" }, auth);
}

export function downloadDocument(id: string): Promise<Blob> {
  return apiDownload(`${DOCUMENTS}${id}/file`);
}
