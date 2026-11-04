import type { NineBoxEntry } from "../api/assessments";

// Mesmas regras de BackEnd/app/modules/performance/service.py.
export const OKR_WEIGHT = 0.6;
export const BEHAVIORAL_WEIGHT = 0.4;
export const PENALTY_PER_ABSENCE = 5;
export const MAX_PENALTY = 20;
export const MEDIUM_FROM = 50;
export const HIGH_FROM = 75;

export type Band = "low" | "medium" | "high";
export type Tone = "great" | "good" | "neutral" | "warn" | "bad";

export const BAND_LABELS: Record<Band, string> = { low: "Baixo", medium: "Médio", high: "Alto" };
export const BAND_RANGES: Record<Band, string> = {
  low: "abaixo de 50",
  medium: "50 a 74,9",
  high: "75 ou mais",
};

export interface QuadrantInfo {
  name: string;
  performance: Band;
  potential: Band;
  tone: Tone;
  meaning: string;
  action: string;
}

// Linhas de cima para baixo (potencial alto → baixo), colunas da esquerda
// para a direita (desempenho baixo → alto).
export const QUADRANTS: QuadrantInfo[][] = [
  [
    { name: "Enigma", performance: "low", potential: "high", tone: "neutral",
      meaning: "Mostra potencial, mas ainda não entrega o esperado.",
      action: "Entenda o que trava (função, contexto ou apoio) e monte um plano de desenvolvimento." },
    { name: "Forte Potencial", performance: "medium", potential: "high", tone: "good",
      meaning: "Tem muito potencial, e as entregas ainda podem crescer.",
      action: "Dê desafios novos com acompanhamento próximo para acelerar as entregas." },
    { name: "Estrela", performance: "high", potential: "high", tone: "great",
      meaning: "Entrega acima do esperado e tem alto potencial de crescimento.",
      action: "Planeje sucessão e desafios maiores, e cuide da retenção." },
  ],
  [
    { name: "Questionável", performance: "low", potential: "medium", tone: "warn",
      meaning: "Entrega abaixo do esperado, com potencial moderado.",
      action: "Combine metas claras de curto prazo e acompanhe de perto." },
    { name: "Mantenedor", performance: "medium", potential: "medium", tone: "neutral",
      meaning: "Entrega o esperado e tem potencial moderado.",
      action: "Mantenha o engajamento com metas de desenvolvimento claras." },
    { name: "Forte Desempenho", performance: "high", potential: "medium", tone: "good",
      meaning: "Entrega acima do esperado, com espaço para crescer.",
      action: "Reconheça as entregas e ofereça desenvolvimento para ampliar o potencial." },
  ],
  [
    { name: "Insuficiente", performance: "low", potential: "low", tone: "bad",
      meaning: "Desempenho e potencial abaixo do esperado.",
      action: "Faça um plano de melhoria com prazo. Se não evoluir, reavalie a posição." },
    { name: "Eficaz", performance: "medium", potential: "low", tone: "warn",
      meaning: "Entrega o esperado na função atual, com pouco espaço para crescer.",
      action: "Mantenha na função e ofereça capacitação pontual." },
    { name: "Especialista", performance: "high", potential: "low", tone: "neutral",
      meaning: "Entrega muito bem na função atual, com pouco perfil ou interesse em crescer.",
      action: "Valorize a especialidade e use a pessoa como referência técnica." },
  ],
];

export const QUADRANT_BY_NAME = new Map(QUADRANTS.flat().map((item) => [item.name, item]));

export function bandOf(value: number): Band {
  if (value >= HIGH_FROM) return "high";
  if (value >= MEDIUM_FROM) return "medium";
  return "low";
}

export function formatScore(value: number | null | undefined): string {
  return value === null || value === undefined
    ? "—"
    : value.toLocaleString("pt-BR", { maximumFractionDigits: 1 });
}

export interface Breakdown {
  okrPart: number;
  behavioralPart: number;
  penalty: number;
}

/** As parcelas que somam o eixo X, para mostrar a conta de cada pessoa. */
export function breakdownOf(entry: NineBoxEntry): Breakdown | null {
  if (entry.okr_score === null || entry.behavioral_score === null) return null;
  return {
    okrPart: entry.okr_score * OKR_WEIGHT,
    behavioralPart: entry.behavioral_score * BEHAVIORAL_WEIGHT,
    penalty: entry.absence_penalty,
  };
}

export const MISSING_LABELS: Record<string, string> = {
  okr: "Metas",
  avaliacao_360: "Avaliação 360° concluída",
  potencial: "Avaliação de potencial",
};
