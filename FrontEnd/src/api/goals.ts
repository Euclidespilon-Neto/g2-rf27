
import { apiRequest } from "./client";

export type GoalStatus = "active" | "completed" | "cancelled";

export type ProgressStatus = "pending" | "approved" | "rejected";

export interface ProgressRequest {
  id: string;
  goal_id: string;
  goal_title: string;
  employee_id: string;
  employee_name: string;
  previous_value: number;
  requested_value: number;
  target_value: number;
  unit: string | null;
  note: string | null;
  status: ProgressStatus;
  reviewer_name: string | null;
  review_comment: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface Goal {
  id: string;
  employee_id: string;
  title: string;
  description: string | null;
  target_value: number;
  current_value: number;
  unit: string | null;
  start_date: string | null;
  due_date: string | null;
  status: GoalStatus;
  created_at: string;
  // Aceite digital: sem ele a meta não vale nem recebe progresso.
  accepted_at?: string | null;
  latest_request?: ProgressRequest | null;
}

export interface GoalCreate {
  employee_id: string;
  title: string;
  description?: string | null;
  target_value: number;
  current_value?: number;
  unit?: string | null;
  start_date?: string | null;
  due_date?: string | null;
  status?: GoalStatus;
}

export function listGoals(employeeId?: string): Promise<Goal[]> {
  const query = employeeId
    ? `?employee_id=${encodeURIComponent(employeeId)}`
    : "";

  return apiRequest<Goal[]>(
    `/goals/${query}`,
    {},
    { authenticated: true },
  );
}

export function createGoal(payload: GoalCreate): Promise<Goal> {
  return apiRequest<Goal>(
    "/goals/",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { authenticated: true },
  );
}

const auth = { authenticated: true };

/** O dono da meta informa o progresso; só vale depois que o gestor aprova. */
export function requestProgress(goalId: string, requestedValue: number, note: string | null): Promise<ProgressRequest> {
  return apiRequest<ProgressRequest>(
    `/goals/${goalId}/progress-requests`,
    { method: "POST", body: JSON.stringify({ requested_value: requestedValue, note }) },
    auth,
  );
}

export function listReviewableRequests(): Promise<ProgressRequest[]> {
  return apiRequest<ProgressRequest[]>("/goals/progress-requests", {}, auth);
}

export function getGoalHistory(goalId: string): Promise<ProgressRequest[]> {
  return apiRequest<ProgressRequest[]>(`/goals/${goalId}/progress-requests`, {}, auth);
}

export function approveProgress(requestId: string, comment?: string): Promise<ProgressRequest> {
  return apiRequest<ProgressRequest>(
    `/goals/progress-requests/${requestId}/approve`,
    { method: "POST", body: JSON.stringify({ comment: comment || null }) },
    auth,
  );
}

export function rejectProgress(requestId: string, comment: string): Promise<ProgressRequest> {
  return apiRequest<ProgressRequest>(
    `/goals/progress-requests/${requestId}/reject`,
    { method: "POST", body: JSON.stringify({ comment }) },
    auth,
  );
}

export interface GoalUpdate {
  title?: string;
  description?: string | null;
  target_value?: number;
  unit?: string | null;
  start_date?: string | null;
  due_date?: string | null;
  status?: "active" | "cancelled";
}

/** Corrige a meta. O valor atual só muda pelo progresso aprovado. */
export function updateGoal(goalId: string, changes: GoalUpdate): Promise<Goal> {
  return apiRequest<Goal>(`/goals/${goalId}`, { method: "PATCH", body: JSON.stringify(changes) }, auth);
}

export function deleteGoal(goalId: string): Promise<void> {
  return apiRequest<void>(`/goals/${goalId}`, { method: "DELETE" }, auth);
}

/** Aceite digital do dono da meta, com registro na trilha de auditoria. */
export function acceptGoal(goalId: string): Promise<Goal> {
  return apiRequest<Goal>(`/goals/${goalId}/accept`, { method: "POST" }, auth);
}
