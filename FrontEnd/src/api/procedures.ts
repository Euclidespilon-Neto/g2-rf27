import { apiRequest } from "./client";

// Rascunho, aguardando o gestor, aguardando o gerente, publicado ou devolvido.
export type ProcedureStatus = "draft" | "pending_supervisor" | "pending_manager" | "published" | "rejected";

export const PROCEDURE_STATUS_LABELS: Record<ProcedureStatus, string> = {
  draft: "Rascunho",
  pending_supervisor: "Aguardando gestor",
  pending_manager: "Aguardando gerente",
  published: "Publicado",
  rejected: "Devolvido",
};

export interface ProcedureReview {
  action: "submitted" | "approved" | "rejected";
  stage: string;
  reviewer_name: string | null;
  comment: string | null;
  created_at: string;
}

export interface Procedure {
  id: string;
  title: string;
  summary: string | null;
  // Nome da categoria cadastrada pelo RH.
  category: string | null;
  category_id?: string | null;
  area_id: string | null;
  area_name: string | null;
  status: ProcedureStatus;
  content: string;
  version: number;
  created_by_id: string | null;
  created_by_name?: string | null;
  updated_by_id: string | null;
  updated_by_name: string | null;
  created_at: string;
  updated_at: string;
  current_reviewer_name?: string | null;
  rejection_reason?: string | null;
  reviews?: ProcedureReview[];
}

export interface ProcedureInput {
  title: string;
  summary: string;
  category_id: string | null;
  area_id: string | null;
  content: string;
}

export interface ProcedureFilters {
  q: string;
  area_id: string;
  category_id?: string;
  status: ProcedureStatus | "";
}

const PROCEDURES = "/procedures/";
const auth = { authenticated: true };

export function listProcedures(filters: ProcedureFilters): Promise<Procedure[]> {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value)).toString();
  return apiRequest<Procedure[]>(`${PROCEDURES}${query ? `?${query}` : ""}`, {}, auth);
}

export function getProcedure(id: string): Promise<Procedure> {
  return apiRequest<Procedure>(`${PROCEDURES}${id}`, {}, auth);
}

export function createProcedure(input: ProcedureInput): Promise<Procedure> {
  return apiRequest<Procedure>(PROCEDURES, { method: "POST", body: JSON.stringify(input) }, auth);
}

export function updateProcedure(id: string, input: ProcedureInput): Promise<Procedure> {
  return apiRequest<Procedure>(`${PROCEDURES}${id}`, { method: "PATCH", body: JSON.stringify(input) }, auth);
}

export function deleteProcedure(id: string): Promise<void> {
  return apiRequest<void>(`${PROCEDURES}${id}`, { method: "DELETE" }, auth);
}

/** Envia ao gestor do autor; sem ninguém acima, já publica. */
export function submitProcedure(id: string): Promise<Procedure> {
  return apiRequest<Procedure>(`${PROCEDURES}${id}/submit`, { method: "POST" }, auth);
}

export function approveProcedure(id: string): Promise<Procedure> {
  return apiRequest<Procedure>(`${PROCEDURES}${id}/approve`, { method: "POST", body: JSON.stringify({}) }, auth);
}

export function rejectProcedure(id: string, comment: string): Promise<Procedure> {
  return apiRequest<Procedure>(`${PROCEDURES}${id}/reject`, { method: "POST", body: JSON.stringify({ comment }) }, auth);
}

/** Procedimentos que esperam a aprovação de quem está logado. */
export function listAwaitingMyReview(): Promise<Procedure[]> {
  return apiRequest<Procedure[]>(`${PROCEDURES}approvals`, {}, auth);
}
