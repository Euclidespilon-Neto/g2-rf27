import { ApiError } from "../api/client";
import type { ProgressRequest } from "../api/goals";

export const PROGRESS_STATUS_LABELS: Record<ProgressRequest["status"], string> = {
  pending: "Aguardando aprovação",
  approved: "Aprovado",
  rejected: "Recusado",
};

export function formatValue(value: number, unit: string | null) {
  const number = value.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
  return unit ? `${number} ${unit}` : number;
}

export function formatDateTime(value: string) {
  return new Date(value).toLocaleDateString("pt-BR");
}

export function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError || error instanceof Error ? error.message : fallback;
}
