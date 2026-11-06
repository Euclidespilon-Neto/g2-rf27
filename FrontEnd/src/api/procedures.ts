import { apiRequest } from "./client";

export type ProcedureStatus = "published" | "draft";

export interface Procedure {
  id: string;
  title: string;
  summary: string | null;
  category: string | null;
  area_id: string | null;
  area_name: string | null;
  status: ProcedureStatus;
  content: string;
  version: number;
  created_by_id: string | null;
  updated_by_id: string | null;
  updated_by_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProcedureInput {
  title: string;
  summary: string;
  category: string;
  area_id: string | null;
  status: ProcedureStatus;
  content: string;
}

export interface ProcedureFilters {
  q: string;
  area_id: string;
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
