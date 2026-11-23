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

export interface EmployeeDetail extends Employee {
  // Só vem para a própria pessoa ou quem pode alterar colaboradores.
  cpf: string | null;
  phone: string | null;
  birth_date: string | null;
  admission_date: string | null;
  monthly_working_hours: number | null;
}

export type EmployeeChanges = Partial<Pick<EmployeeDetail,
  "full_name" | "email" | "cpf" | "phone" | "position" | "birth_date" | "admission_date" | "monthly_working_hours">>;

export function getEmployee(id: string): Promise<EmployeeDetail> {
  return apiRequest<EmployeeDetail>(`/people/${id}`, {}, { authenticated: true });
}

export function updateEmployee(id: string, changes: EmployeeChanges): Promise<EmployeeDetail> {
  return apiRequest<EmployeeDetail>(`/people/${id}`, { method: "PATCH", body: JSON.stringify(changes) }, { authenticated: true });
}

export function setEmployeeActive(id: string, active: boolean): Promise<EmployeeDetail> {
  return apiRequest<EmployeeDetail>(`/people/${id}/${active ? "activate" : "deactivate"}`, { method: "POST" }, { authenticated: true });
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

export function getOrgChart(asOf?: string): Promise<OrgNode[]> {
  const query = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
  return apiRequest<OrgNode[]>(`/people/org-chart${query}`, {}, { authenticated: true });
}

export function updateOrganization(id: string, changes: OrganizationChanges): Promise<OrgNode> {
  return apiRequest<OrgNode>(
    `/people/${id}/organization`,
    { method: "PATCH", body: JSON.stringify(changes) },
    { authenticated: true },
  );
}
