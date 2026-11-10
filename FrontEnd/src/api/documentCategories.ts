import { apiRequest } from "./client";

export interface DocumentCategory {
  id: string;
  name: string;
  // Quantos documentos usam a categoria.
  documents: number;
}

const CATEGORIES = "/document-categories/";
const auth = { authenticated: true };

export function listDocumentCategories(): Promise<DocumentCategory[]> {
  return apiRequest<DocumentCategory[]>(CATEGORIES, {}, auth);
}

export function createDocumentCategory(name: string): Promise<DocumentCategory> {
  return apiRequest<DocumentCategory>(CATEGORIES, { method: "POST", body: JSON.stringify({ name }) }, auth);
}

export function renameDocumentCategory(id: string, name: string): Promise<DocumentCategory> {
  return apiRequest<DocumentCategory>(`${CATEGORIES}${id}`, { method: "PATCH", body: JSON.stringify({ name }) }, auth);
}

export function deleteDocumentCategory(id: string): Promise<void> {
  return apiRequest<void>(`${CATEGORIES}${id}`, { method: "DELETE" }, auth);
}
