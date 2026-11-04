import { apiRequest } from "./client";

export interface AreaMember {
  id: string;
  full_name: string;
  email: string;
}

export interface Area {
  id: string;
  name: string;
  description: string | null;
  members: AreaMember[];
  created_at: string;
  updated_at: string;
}

export interface AreaInput {
  name: string;
  description: string | null;
}

const AREAS = "/areas/";
const auth = { authenticated: true };

export function listAreas(): Promise<Area[]> {
  return apiRequest<Area[]>(AREAS, {}, auth);
}

export function createArea(input: AreaInput): Promise<Area> {
  return apiRequest<Area>(AREAS, { method: "POST", body: JSON.stringify(input) }, auth);
}

export function updateArea(id: string, input: AreaInput): Promise<Area> {
  return apiRequest<Area>(`${AREAS}${id}`, { method: "PATCH", body: JSON.stringify(input) }, auth);
}

export function deleteArea(id: string): Promise<void> {
  return apiRequest<void>(`${AREAS}${id}`, { method: "DELETE" }, auth);
}

export function addAreaMember(id: string, employeeId: string): Promise<Area> {
  return apiRequest<Area>(`${AREAS}${id}/members/${employeeId}`, { method: "POST" }, auth);
}

export function removeAreaMember(id: string, employeeId: string): Promise<Area> {
  return apiRequest<Area>(`${AREAS}${id}/members/${employeeId}`, { method: "DELETE" }, auth);
}
