import { apiRequest } from "./client";

export interface Routine {
  key: string;
  name: string;
  description: string;
  href: string;
  group: string;
}

export interface RoutineList {
  total: number;
  routines: Routine[];
}

export function listRoutines(): Promise<RoutineList> {
  return apiRequest<RoutineList>("/routines/", {}, { authenticated: true });
}
