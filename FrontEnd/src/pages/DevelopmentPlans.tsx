import { useState } from "react";
import { ApiError } from "../api/client";
import { savePdca, type Assessment, type PdcaPlan, type PdcaStage } from "../api/assessments";
import "./DevelopmentPlans.css";

const STAGES: { value: PdcaStage; label: string; hint: string }[] = [
  { value: "plan", label: "Planejar", hint: "Definir objetivos e ações" },
  { value: "do", label: "Executar", hint: "Colocar as ações em prática" },
  { value: "check", label: "Checar", hint: "Conferir os resultados" },
  { value: "act", label: "Agir", hint: "Ajustar e padronizar" },
];

const EMPTY_PLAN: PdcaPlan = { current_stage: "plan", objectives: [], development_actions: [] };

function planOf(assessment: Assessment): PdcaPlan {
  return { ...EMPTY_PLAN, ...assessment.pdca };
}

function hasContent(plan: PdcaPlan) {
  return plan.objectives.length > 0 || plan.development_actions.length > 0;
}

function doneLabel(plan: PdcaPlan) {
  const total = plan.development_actions.length;
  const done = plan.development_actions.filter((action) => action.completed).length;
  return `${done} de ${total} ${total === 1 ? "ação concluída" : "ações concluídas"}`;
}

function formatDeadline(value: string | null) {
  return value ? new Date(`${value.slice(0, 10)}T12:00:00`).toLocaleDateString("pt-BR") : "sem prazo";
}

function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

function StageSteps({ stage }: { stage: PdcaStage }) {
  const current = STAGES.findIndex((item) => item.value === stage);
  return (
    <ol className="pdca-steps" aria-label="Etapa do PDCA">
      {STAGES.map((item, index) => (
        <li key={item.value} className={index < current ? "pdca-steps__done" : index === current ? "pdca-steps__current" : undefined}
          aria-current={index === current ? "step" : undefined}>
          <strong>{item.label}</strong>
          <small>{item.hint}</small>
        </li>
      ))}
    </ol>
  );
}

interface MyPlanProps {
  assessments: Assessment[];
  myId: string;
  onSaved: (message: string) => void;
}

/** O avaliado vê o plano mais recente e marca as ações que concluiu. */
export function MyDevelopmentPlan({ assessments, myId, onSaved }: MyPlanProps) {
  const mine = assessments
    .filter((item) => item.employee_id === myId && item.pdca && hasContent(planOf(item)))
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (!mine) return null;
  const plan = planOf(mine);

  async function toggle(index: number) {
    setBusy(true);
    setError("");
    try {
      await savePdca(mine.id, {
        ...plan,
        development_actions: plan.development_actions.map((action, position) =>
          position === index ? { ...action, completed: !action.completed } : action),
      });
      onSaved("Plano de desenvolvimento atualizado.");
    } catch (err) {
      setError(errorText(err, "Não foi possível salvar o plano."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="goals-page__panel pdca" aria-label="Meu plano de desenvolvimento">
      <h2>Meu plano de desenvolvimento</h2>
      <p className="goals-page__hint">Montado pelo seu gestor a partir da Avaliação 360°. {doneLabel(plan)}.</p>
      <StageSteps stage={plan.current_stage} />
      {plan.objectives.length > 0 && (
        <>
          <h3>Objetivos</h3>
          <ul className="pdca-objectives">{plan.objectives.map((item) => <li key={item}>{item}</li>)}</ul>
        </>
      )}
      <h3>Ações</h3>
      <ul className="pdca-actions">
        {plan.development_actions.map((action, index) => (
          <li key={`${action.competency}-${index}`} className={action.completed ? "pdca-actions__done" : undefined}>
            <label>
              <input type="checkbox" checked={action.completed} disabled={busy} onChange={() => void toggle(index)} />
              <span><strong>{action.competency}</strong> {action.action}</span>
            </label>
            <small>Prazo: {formatDeadline(action.deadline)}</small>
          </li>
        ))}
      </ul>
      {error && <p className="pdca__error" role="alert">{error}</p>}
    </section>
  );
}
