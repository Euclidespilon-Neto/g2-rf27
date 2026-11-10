import { apiRequest } from "./client";

export interface ProcedureCategory {
  id: string;
  name: string;
  // Quantos procedimentos usam a categoria.
  procedures: number;
}

const CATEGORIES = "/procedure-categories/";
const auth = { authenticated: true };

export function listProcedureCategories(): Promise<ProcedureCategory[]> {
  return apiRequest<ProcedureCategory[]>(CATEGORIES, {}, auth);
}

export function createProcedureCategory(name: string): Promise<ProcedureCategory> {
  return apiRequest<ProcedureCategory>(CATEGORIES, { method: "POST", body: JSON.stringify({ name }) }, auth);
}

export function renameProcedureCategory(id: string, name: string): Promise<ProcedureCategory> {
  return apiRequest<ProcedureCategory>(`${CATEGORIES}${id}`, { method: "PATCH", body: JSON.stringify({ name }) }, auth);
}

export function deleteProcedureCategory(id: string): Promise<void> {
  return apiRequest<void>(`${CATEGORIES}${id}`, { method: "DELETE" }, auth);
}
