import { apiRequest } from "./client";

export interface Employee {
  id: string;
  full_name: string;
  email: string;
  department: string | null;
  position: string | null;
  is_active: boolean;
  created_at: string;
}

export function listEmployees(): Promise<Employee[]> {
  return apiRequest<Employee[]>("/people/", {}, { authenticated: true });
}
