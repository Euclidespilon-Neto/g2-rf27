import { apiRequest } from "./client";

export type PermissionActionName = "view" | "export" | "create" | "update" | "delete" | "answer";

export interface PermissionAction {
  key: string;
  action: PermissionActionName;
  description: string;
}

export interface PermissionModule {
  key: string;
  name: string;
  actions: PermissionAction[];
}

export interface GroupMember {
  id: string;
  full_name: string;
  email: string;
}

export interface PermissionGroup {
  id: string;
  name: string;
  description: string | null;
  permissions: string[];
  members: GroupMember[];
  created_at: string;
  updated_at: string;
}

export interface GroupInput {
  name: string;
  description: string | null;
  permissions?: string[];
}

const GROUPS = "/permissions/groups";
const auth = { authenticated: true };

export function listPermissionCatalog(): Promise<PermissionModule[]> {
  return apiRequest<PermissionModule[]>("/permissions/", {}, auth);
}

export function getMyPermissions(): Promise<string[]> {
  return apiRequest<string[]>("/permissions/me", {}, auth);
}

export function listGroups(): Promise<PermissionGroup[]> {
  return apiRequest<PermissionGroup[]>(GROUPS, {}, auth);
}

export function createGroup(input: GroupInput): Promise<PermissionGroup> {
  return apiRequest<PermissionGroup>(GROUPS, { method: "POST", body: JSON.stringify(input) }, auth);
}

export function updateGroup(id: string, input: GroupInput): Promise<PermissionGroup> {
  return apiRequest<PermissionGroup>(`${GROUPS}/${id}`, { method: "PATCH", body: JSON.stringify(input) }, auth);
}

export function deleteGroup(id: string): Promise<void> {
  return apiRequest<void>(`${GROUPS}/${id}`, { method: "DELETE" }, auth);
}

export function setGroupPermissions(id: string, permissions: string[]): Promise<PermissionGroup> {
  return apiRequest<PermissionGroup>(
    `${GROUPS}/${id}/permissions`,
    { method: "PUT", body: JSON.stringify({ permissions }) },
    auth,
  );
}

export function addGroupMember(id: string, employeeId: string): Promise<PermissionGroup> {
  return apiRequest<PermissionGroup>(`${GROUPS}/${id}/members/${employeeId}`, { method: "POST" }, auth);
}

export function removeGroupMember(id: string, employeeId: string): Promise<PermissionGroup> {
  return apiRequest<PermissionGroup>(`${GROUPS}/${id}/members/${employeeId}`, { method: "DELETE" }, auth);
}
