import { apiRequest } from "./client";

export interface Employee {
  id: string;
  full_name: string;
  email: string;
  department: string | null;
  area_id?: string | null;
  area_name?: string | null;
  position: string | null;
  is_active: boolean;
  created_at: string;
}

export function listEmployees(): Promise<Employee[]> {
  return apiRequest<Employee[]>("/people/", {}, { authenticated: true });
}

export interface OrgNode {
  id: string;
  full_name: string;
  email: string;
  position: string | null;
  area_id: string | null;
  area_name: string | null;
  manager_id: string | null;
}

export interface OrganizationChanges {
  area_id?: string | null;
  manager_id?: string | null;
}

export function getOrgChart(): Promise<OrgNode[]> {
  return apiRequest<OrgNode[]>("/people/org-chart", {}, { authenticated: true });
}

export function updateOrganization(id: string, changes: OrganizationChanges): Promise<OrgNode> {
  return apiRequest<OrgNode>(
    `/people/${id}/organization`,
    { method: "PATCH", body: JSON.stringify(changes) },
    { authenticated: true },
  );
}
