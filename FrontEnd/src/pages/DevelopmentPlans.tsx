import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { savePdca, type Assessment, type DevelopmentAction, type PdcaPlan, type PdcaStage } from "../api/assessments";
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
  if (total === 0) return "Sem ações ainda";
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

interface EditorProps {
  assessment: Assessment;
  name: string;
  onSaved: (message: string) => void;
  onClose: () => void;
}

function PlanEditor({ assessment, name, onSaved, onClose }: EditorProps) {
  const initial = planOf(assessment);
  const [stage, setStage] = useState<PdcaStage>(initial.current_stage);
  const [objectives, setObjectives] = useState<string[]>(initial.objectives.length ? initial.objectives : [""]);
  const [actions, setActions] = useState<DevelopmentAction[]>(initial.development_actions);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function updateAction(index: number, changes: Partial<DevelopmentAction>) {
    setActions((current) => current.map((action, position) => (position === index ? { ...action, ...changes } : action)));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await savePdca(assessment.id, {
        current_stage: stage,
        objectives: objectives.map((item) => item.trim()).filter(Boolean),
        development_actions: actions.map((action) => ({ ...action, deadline: action.deadline || null })),
      });
      onSaved(`Plano de ${name} salvo.`);
    } catch (err) {
      setError(errorText(err, "Não foi possível salvar o plano."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="pdca-editor" onSubmit={submit} aria-label={`Plano de ${name}`}>
      <label className="pdca-editor__stage">
        Etapa do PDCA
        <select value={stage} onChange={(event) => setStage(event.target.value as PdcaStage)}>
          {STAGES.map((item) => <option key={item.value} value={item.value}>{item.label}: {item.hint}</option>)}
        </select>
      </label>

      <fieldset>
        <legend>Objetivos (até 10)</legend>
        {objectives.map((objective, index) => (
          <div className="pdca-editor__row" key={index}>
            <input value={objective} maxLength={200} aria-label={`Objetivo ${index + 1}`} placeholder="Ex.: Melhorar a comunicação com o time"
              onChange={(event) => setObjectives((current) => current.map((item, position) => (position === index ? event.target.value : item)))} />
            <button type="button" className="pdca-editor__remove" aria-label={`Remover objetivo ${index + 1}`}
              onClick={() => setObjectives((current) => current.filter((_, position) => position !== index))}>×</button>
          </div>
        ))}
        {objectives.length < 10 && (
          <button type="button" className="pdca-editor__add" onClick={() => setObjectives((current) => [...current, ""])}>+ Objetivo</button>
        )}
      </fieldset>

      <fieldset>
        <legend>Ações (até 20)</legend>
        {actions.map((action, index) => (
          <div className="pdca-editor__action" key={index}>
            <input value={action.competency} maxLength={80} required aria-label={`Competência da ação ${index + 1}`} placeholder="Competência"
              onChange={(event) => updateAction(index, { competency: event.target.value })} />
            <input value={action.action} maxLength={300} required aria-label={`Ação ${index + 1}`} placeholder="O que fazer"
              onChange={(event) => updateAction(index, { action: event.target.value })} />
            <input type="date" value={action.deadline?.slice(0, 10) ?? ""} aria-label={`Prazo da ação ${index + 1}`}
              onChange={(event) => updateAction(index, { deadline: event.target.value || null })} />
            <label className="pdca-editor__check">
              <input type="checkbox" checked={action.completed} onChange={(event) => updateAction(index, { completed: event.target.checked })} />
              Concluída
            </label>
            <button type="button" className="pdca-editor__remove" aria-label={`Remover ação ${index + 1}`}
              onClick={() => setActions((current) => current.filter((_, position) => position !== index))}>×</button>
          </div>
        ))}
        {actions.length < 20 && (
          <button type="button" className="pdca-editor__add"
            onClick={() => setActions((current) => [...current, { competency: "", action: "", deadline: null, completed: false }])}>
            + Ação
          </button>
        )}
      </fieldset>

      {error && <p className="pdca__error" role="alert">{error}</p>}
      <div className="pdca-editor__buttons">
        <button type="submit" disabled={busy}>{busy ? "Salvando..." : "Salvar plano"}</button>
        <button type="button" className="goals-page__secondary" onClick={onClose}>Fechar</button>
      </div>
    </form>
  );
}

interface TeamPlansProps {
  assessments: Assessment[];
  editableIds: Set<string>;
  nameOf: (employeeId: string) => string;
  onSaved: (message: string) => void;
}

/** O gestor monta o plano de cada avaliação da equipe. */
export function TeamDevelopmentPlans({ assessments, editableIds, nameOf, onSaved }: TeamPlansProps) {
  const [openId, setOpenId] = useState<string | null>(null);
  const editable = assessments.filter((item) => editableIds.has(item.employee_id));
  if (editable.length === 0) return null;

  return (
    <section className="goals-page__panel pdca" aria-label="Planos de desenvolvimento da equipe">
      <h2>Planos de desenvolvimento da equipe</h2>
      <p className="goals-page__hint">Transforme o resultado da 360° em ações com prazo e acompanhe pelo ciclo PDCA.</p>
      <ul className="pdca-team">
        {editable.map((assessment) => {
          const plan = planOf(assessment);
          const stage = STAGES.find((item) => item.value === plan.current_stage)?.label;
          const name = nameOf(assessment.employee_id);
          return (
            <li key={assessment.id}>
              <div className="pdca-team__row">
                <span>
                  <strong>{name}</strong>
                  <small>{hasContent(plan) ? `${stage} · ${doneLabel(plan)}` : "Sem plano ainda"}</small>
                </span>
                {openId !== assessment.id && (
                  <button type="button" className="goals-page__secondary" aria-label={`Abrir plano de ${name}`}
                    onClick={() => setOpenId(assessment.id)}>
                    {hasContent(plan) ? "Abrir plano" : "Montar plano"}
                  </button>
                )}
              </div>
              {openId === assessment.id && (
                <PlanEditor key={assessment.id} assessment={assessment} name={name}
                  onClose={() => setOpenId(null)}
                  onSaved={(message) => { setOpenId(null); onSaved(message); }} />
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
