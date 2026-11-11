import { apiRequest } from "./client";

export type OccurrenceType = "absence" | "lateness" | "other";

export const OCCURRENCE_TYPE_LABELS: Record<OccurrenceType, string> = {
  absence: "Falta",
  lateness: "Atraso",
  other: "Outro",
};

export interface Occurrence {
  id: string;
  employee_id: string;
  employee_name: string | null;
  occurrence_date: string;
  occurrence_type: OccurrenceType;
  duration_hours: number;
  is_justified: boolean;
  notes: string | null;
  registered_by_name: string | null;
  created_at: string;
}

export interface OccurrenceInput {
  occurrence_date: string;
  occurrence_type: OccurrenceType;
  duration_hours: number;
  is_justified: boolean;
  notes: string | null;
}

export interface AttendanceSummaryRow {
  employee_id: string;
  employee_name: string;
  area_name: string | null;
  planned_hours: number | null;
  absence_hours: number;
  justified_absence_hours: number;
  unjustified_absence_hours: number;
  lateness_hours: number;
  absenteeism_percentage: number | null;
  occurrences_count: number;
}

const ATTENDANCE = "/attendance";
const auth = { authenticated: true };

/** Primeiro e último dia do mês `AAAA-MM`. */
export function monthBounds(month: string): [string, string] {
  const [year, number] = month.split("-").map(Number);
  const lastDay = new Date(year, number, 0).getDate();
  return [`${month}-01`, `${month}-${String(lastDay).padStart(2, "0")}`];
}

export function getMonthSummary(month: string): Promise<AttendanceSummaryRow[]> {
  return apiRequest<AttendanceSummaryRow[]>(`${ATTENDANCE}/summary?month=${month}`, {}, auth);
}

export function listOccurrences(employeeId: string, month: string): Promise<Occurrence[]> {
  const [start, end] = monthBounds(month);
  return apiRequest<Occurrence[]>(
    `${ATTENDANCE}/employee/${encodeURIComponent(employeeId)}?start_date=${start}&end_date=${end}`,
    {},
    auth,
  );
}

export function createOccurrence(employeeId: string, input: OccurrenceInput): Promise<Occurrence> {
  return apiRequest<Occurrence>(
    `${ATTENDANCE}/`,
    { method: "POST", body: JSON.stringify({ employee_id: employeeId, ...input }) },
    auth,
  );
}

export function updateOccurrence(id: string, input: OccurrenceInput): Promise<Occurrence> {
  return apiRequest<Occurrence>(`${ATTENDANCE}/${id}`, { method: "PUT", body: JSON.stringify(input) }, auth);
}

export function deleteOccurrence(id: string): Promise<void> {
  return apiRequest<void>(`${ATTENDANCE}/${id}`, { method: "DELETE" }, auth);
}
