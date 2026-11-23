import { apiRequest } from "./client";
import { getMyPermissions } from "./permissions";

export type Perspective = "self" | "manager" | "peer" | "subordinate";
export type AssessmentStatus = "planning" | "in_progress" | "completed";

export type PdcaStage = "plan" | "do" | "check" | "act";

export interface DevelopmentAction {
  competency: string;
  action: string;
  deadline: string | null;
  completed: boolean;
}

export interface PdcaPlan {
  current_stage: PdcaStage;
  objectives: string[];
  development_actions: DevelopmentAction[];
}

export interface Assessment {
  id: string;
  employee_id: string;
  status: AssessmentStatus;
  score: number | null;
  created_at: string;
  pdca?: PdcaPlan;
}

export interface AssessmentCreate {
  employee_id: string;
  participants: { evaluator_id: string; feedback_type: Perspective }[];
}

export interface PendingAssessment {
  assessment_id: string;
  employee_id: string;
  employee_name: string;
  feedback_type: Perspective;
  status: AssessmentStatus;
}

export interface LikertQuestion {
  id: string;
  title: string;
  description: string | null;
  category: string | null;
  is_active: boolean;
  is_required: boolean;
}

export interface MyResponse {
  question_id: string;
  score_value: number;
}

export interface PerspectiveResult {
  perspective: Perspective;
  responses_count: number;
  average_score: number | null;
}

export interface AssessmentResults {
  assessment_id: string;
  status: AssessmentStatus;
  score: number | null;
  perspectives: PerspectiveResult[];
}

export interface PotentialCreate {
  learning_agility: number;
  leadership: number;
  ambition: number;
}

export interface NineBoxEntry {
  employee_id: string;
  okr_score: number | null;
  behavioral_score: number | null;
  absence_penalty: number;
  performance_x: number | null;
  potential_y: number | null;
  quadrant: string | null;
  missing: string[];
  // Meses de casa e se é Estrela com menos de 6 meses (Banca de Calibração).
  tenure_months?: number | null;
  incongruent?: boolean;
}

export const PERSPECTIVE_LABELS: Record<Perspective, string> = {
  self: "Autoavaliação",
  manager: "Gestor",
  peer: "Pares",
  subordinate: "Liderados",
};

export const STATUS_LABELS: Record<AssessmentStatus, string> = {
  planning: "Aguardando respostas",
  in_progress: "Em andamento",
  completed: "Concluída",
};

// Linhas: potencial alto, médio e baixo. Colunas: desempenho baixo, médio e alto.
export const NINE_BOX_GRID = [
  ["Enigma", "Forte Potencial", "Estrela"],
  ["Questionável", "Mantenedor", "Forte Desempenho"],
  ["Insuficiente", "Eficaz", "Especialista"],
];

const ASSESSMENTS = "/assessment/360";

function get<T>(path: string): Promise<T> {
  return apiRequest<T>(path, {}, { authenticated: true });
}

function send<T>(path: string, method: string, body?: unknown): Promise<T> {
  return apiRequest<T>(
    path,
    { method, body: body === undefined ? undefined : JSON.stringify(body) },
    { authenticated: true },
  );
}

export function listAssessments(): Promise<Assessment[]> {
  return get(`${ASSESSMENTS}/`);
}

export function listPendingAssessments(): Promise<PendingAssessment[]> {
  return get(`${ASSESSMENTS}/pending`);
}

export function createAssessment(payload: AssessmentCreate): Promise<Assessment> {
  return send(`${ASSESSMENTS}/`, "POST", payload);
}

export function closeAssessment(id: string): Promise<Assessment> {
  return send(`${ASSESSMENTS}/${id}/close`, "POST");
}

export function getAssessmentResults(id: string): Promise<AssessmentResults> {
  return get(`${ASSESSMENTS}/${id}/results`);
}

export function listMyResponses(id: string): Promise<MyResponse[]> {
  return get(`${ASSESSMENTS}/${id}/responses`);
}

export function saveResponse(
  id: string,
  questionId: string,
  scoreValue: number,
): Promise<MyResponse> {
  return send(`${ASSESSMENTS}/${id}/questions/${questionId}/response`, "PUT", {
    score_value: scoreValue,
  });
}

export function finalizeAssessment(id: string): Promise<unknown> {
  return send(`${ASSESSMENTS}/${id}/finalize`, "POST");
}

export function listQuestions(): Promise<LikertQuestion[]> {
  return get("/surveys/questions");
}

export async function createQuestion(
  title: string,
  category: string,
): Promise<LikertQuestion> {
  const scales = await get<{ id: string }[]>("/surveys/scales");
  const scale =
    scales[0] ??
    (await send<{ id: string }>("/surveys/scales", "POST", {
      name: "Concordância de 1 a 5",
    }));

  return send("/surveys/questions", "POST", {
    title,
    category: category || null,
    likert_scale_id: scale.id,
  });
}

export function listNineBox(): Promise<NineBoxEntry[]> {
  return get("/performance/nine-box");
}

export function getNineBox(employeeId: string): Promise<NineBoxEntry> {
  return get(`/performance/nine-box/${employeeId}`);
}

export function createPotential(
  employeeId: string,
  payload: PotentialCreate,
): Promise<unknown> {
  return send(`/performance/potential/${employeeId}`, "POST", payload);
}

export async function loadEvaluationSummary() {
  const [permissions, assessments] = await Promise.all([
    getMyPermissions(),
    listAssessments(),
  ]);
  // Só quem vê o 9-Box de todos recebe a matriz; para os demais, o card fica zerado.
  const nineBox = permissions.includes("nine_box.view") ? await listNineBox() : [];

  return {
    total: assessments.length,
    completed: assessments.filter((item) => item.status === "completed").length,
    positioned: nineBox.filter((item) => item.quadrant).length,
  };
}

/** Plano de desenvolvimento: o gestor monta; o avaliado marca o que concluiu. */
export function savePdca(assessmentId: string, plan: PdcaPlan): Promise<Assessment> {
  return apiRequest<Assessment>(
    `${ASSESSMENTS}/${assessmentId}/pdca`,
    { method: "PUT", body: JSON.stringify(plan) },
    { authenticated: true },
  );
}
