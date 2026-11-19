import { apiDownload, apiRequest } from "./client";

export type DocumentStatus = "pending_supervisor" | "pending_manager" | "published" | "rejected";

export const DOCUMENT_STATUS_LABELS: Record<DocumentStatus, string> = {
  pending_supervisor: "Aguardando gestor",
  pending_manager: "Aguardando gerente",
  published: "Publicado",
  rejected: "Devolvido",
};

export interface DocumentReview {
  action: "submitted" | "approved" | "rejected";
  stage: string;
  comment: string | null;
  reviewer_name: string | null;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  name: string;
  area_id: string;
  area_name: string;
  category_id?: string | null;
  category_name?: string | null;
  file_name: string;
  content_type: string;
  size_bytes: number;
  chunk_count: number;
  uploaded_by_id: string | null;
  uploaded_by_name?: string | null;
  status: DocumentStatus;
  current_reviewer_name?: string | null;
  rejection_reason?: string | null;
  reviews?: DocumentReview[];
  created_at: string;
}

export interface DocumentUpload {
  name: string;
  /** Só quem pode enviar para qualquer área informa; os outros usam a própria. */
  areaId?: string;
  categoryId?: string;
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

/** Um documento que a pessoa pode ver, mesmo que não esteja na lista carregada. */
export function getDocument(id: string): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(`${DOCUMENTS}${encodeURIComponent(id)}`, {}, auth);
}

export function uploadDocument({ name, areaId, categoryId, file }: DocumentUpload): Promise<DocumentItem> {
  const body = new FormData();
  body.append("name", name);
  if (areaId) body.append("area_id", areaId);
  if (categoryId) body.append("category_id", categoryId);
  body.append("file", file);
  return apiRequest<DocumentItem>(DOCUMENTS, { method: "POST", body }, auth);
}

/** O autor envia o arquivo corrigido, que volta para a aprovação. */
export function replaceDocumentFile(id: string, file: File): Promise<DocumentItem> {
  const body = new FormData();
  body.append("file", file);
  return apiRequest<DocumentItem>(`${DOCUMENTS}${id}/file`, { method: "PUT", body }, auth);
}

export function deleteDocument(id: string): Promise<void> {
  return apiRequest<void>(`${DOCUMENTS}${id}`, { method: "DELETE" }, auth);
}

export function downloadDocument(id: string): Promise<Blob> {
  return apiDownload(`${DOCUMENTS}${id}/file`);
}

/** Documentos que esperam a aprovação de quem está logado. */
export function listAwaitingMyReview(): Promise<DocumentItem[]> {
  return apiRequest<DocumentItem[]>(`${DOCUMENTS}approvals`, {}, auth);
}

export function approveDocument(id: string, comment?: string): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(
    `${DOCUMENTS}${id}/approve`, { method: "POST", body: JSON.stringify({ comment: comment || null }) }, auth,
  );
}

export function rejectDocument(id: string, comment: string): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(
    `${DOCUMENTS}${id}/reject`, { method: "POST", body: JSON.stringify({ comment }) }, auth,
  );
}

export interface DocumentText {
  id: string;
  name: string;
  file_name: string;
  /** markdown para MD; text para TXT e DOCX. */
  format: "markdown" | "text";
  content: string;
}

/** Conteúdo do arquivo para ler na tela, sem baixar. */
export function readDocument(id: string): Promise<DocumentText> {
  return apiRequest<DocumentText>(`${DOCUMENTS}${id}/text`, {}, auth);
}

export interface DocumentSearchResult {
  document_id: string;
  document_name: string;
  area_name: string;
  /** Trecho do documento mais parecido com a pergunta. */
  content: string;
  /** De 0 a 1; quanto maior, mais parecido. */
  similarity: number;
}

export interface DocumentSearchFilters {
  areaId?: string;
  categoryId?: string;
}

/** Busca por significado nos documentos publicados que a pessoa pode ver. */
export async function searchDocuments(
  question: string, { areaId, categoryId }: DocumentSearchFilters = {},
): Promise<DocumentSearchResult[]> {
  const body = JSON.stringify({ question, area_id: areaId || null, category_id: categoryId || null });
  const response = await apiRequest<{ results: DocumentSearchResult[] }>(
    `${DOCUMENTS}search`, { method: "POST", body }, auth,
  );
  return response.results;
}
