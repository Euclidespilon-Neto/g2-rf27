
import { apiRequest } from "./client";

export type GoalStatus = "active" | "completed" | "cancelled";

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
