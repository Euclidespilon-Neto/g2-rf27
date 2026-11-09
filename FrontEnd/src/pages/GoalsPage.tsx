import { useEffect, useState } from "react";
import { getCurrentUser } from "../api/auth";
import { ApiError } from "../api/client";
import {
  createGoal,
  listGoals,
  listReviewableRequests,
  type Goal,
  type GoalCreate,
  type ProgressRequest,
} from "../api/goals";
import { getOrgChart, type OrgNode } from "../api/people";
import { usePermissions } from "../hooks/usePermissions";
import { GoalEditor } from "./GoalEditor";
import { GoalProgress } from "./GoalProgress";
import { formatValue } from "./goalFormat";
import { ProgressApprovals } from "./ProgressApprovals";
import "./GoalsPage.css";

type EmployeeOption = Pick<OrgNode, "id" | "full_name" | "email">;

const initialForm = {
  employee_id: "",
  title: "",
  description: "",
  target_value: "100",
  current_value: "0",
  unit: "%",
  start_date: "",
  due_date: "",
};

function formatDate(value: string | null): string {
  if (!value) return "Sem prazo";
  return new Date(`${value}T12:00:00`).toLocaleDateString("pt-BR");
}

function formatProgress(goal: Goal): number {
  if (goal.target_value <= 0) return 0;
  return Math.min(100, Math.max(0, (goal.current_value / goal.target_value) * 100));
}

function statusLabel(status: Goal["status"]): string {
  const labels = {
    active: "Em andamento",
    completed: "Concluída",
    cancelled: "Cancelada",
  };
  return labels[status];
}

export function GoalsPage() {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [employees, setEmployees] = useState<EmployeeOption[]>([]);
  const [reviewable, setReviewable] = useState<ProgressRequest[]>([]);
  const [myId, setMyId] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [form, setForm] = useState(initialForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const permissions = usePermissions();
  const canCreate = permissions?.has("goals.create") ?? false;
  const canUpdate = permissions?.has("goals.update") ?? false;
  const canDelete = permissions?.has("goals.delete") ?? false;

  // Os nomes vêm do organograma, que todos podem ver.
  useEffect(() => {
    let active = true;
    Promise.all([listGoals(), getOrgChart(), listReviewableRequests(), getCurrentUser()])
      .then(([goalsData, people, requests, me]) => {
        if (!active) return;
        setGoals(goalsData);
        setEmployees(people);
        setReviewable(requests);
        setMyId(me.user.user_id);
        setForm((current) => ({ ...current, employee_id: current.employee_id || people[0]?.id || "" }));
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Não foi possível carregar metas e colaboradores.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [attempt]);

  function loadData() {
    setLoading(true);
    setError("");
    setAttempt((value) => value + 1);
  }

  function reviewed(message: string) {
    setSuccess(message);
    loadData();
  }

  function updateField(
    field: keyof typeof initialForm,
    value: string,
  ) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!form.employee_id) {
      setError("Cadastre ou selecione um colaborador antes de criar a meta.");
      return;
    }

    if (
      form.start_date &&
      form.due_date &&
      form.due_date < form.start_date
    ) {
      setError("O prazo final não pode ser anterior à data inicial.");
      return;
    }

    const payload: GoalCreate = {
      employee_id: form.employee_id,
      title: form.title.trim(),
      description: form.description.trim() || null,
      target_value: Number(form.target_value),
      current_value: Number(form.current_value),
      unit: form.unit.trim() || null,
      start_date: form.start_date || null,
      due_date: form.due_date || null,
      status: "active",
    };

    setSaving(true);

    try {
      await createGoal(payload);
      setSuccess("Meta cadastrada com sucesso.");
      setForm((current) => ({
        ...initialForm,
        employee_id: current.employee_id,
      }));
      loadData();
    } catch (err) {
      setError(
        err instanceof ApiError || err instanceof Error
          ? err.message
          : "Não foi possível cadastrar a meta.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="goals-page">
      <header className="goals-page__header">
        <div>
          <a className="goals-page__back" href="/">
            ← Voltar ao início
          </a>
          <h1>Metas e OKRs</h1>
          <p>{canCreate ? "Cadastre metas e acompanhe o progresso dos colaboradores." : "Informe o progresso das suas metas. O gestor aprova antes de valer."}</p>
        </div>
      </header>

      {error && (
        <div className="goals-page__message goals-page__message--error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="goals-page__message goals-page__message--success" role="status">
          {success}
        </div>
      )}

      <ProgressApprovals requests={reviewable} onReviewed={reviewed} />

      {canCreate && (
        <section className="goals-page__panel">
          <h2>Cadastrar meta</h2>

          <form className="goals-form" onSubmit={handleSubmit}>
            <label>
              Colaborador
              <select
                value={form.employee_id}
                onChange={(event) => updateField("employee_id", event.target.value)}
                required
              >
                <option value="">Selecione um colaborador</option>
                {employees.map((employee) => (
                  <option key={employee.id} value={employee.id}>
                    {employee.full_name} — {employee.email}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Título da meta
              <input
                value={form.title}
                onChange={(event) => updateField("title", event.target.value)}
                minLength={3}
                maxLength={150}
                required
                placeholder="Ex.: Concluir entrega do projeto"
              />
            </label>

            <label>
              Descrição
              <textarea
                value={form.description}
                onChange={(event) => updateField("description", event.target.value)}
                rows={3}
                placeholder="Descreva o resultado esperado"
              />
            </label>

            <div className="goals-form__grid">
              <label>
                Valor-alvo
                <input
                  type="number"
                  min="0.01"
                  step="any"
                  value={form.target_value}
                  onChange={(event) => updateField("target_value", event.target.value)}
                  required
                />
              </label>

              <label>
                Valor atual
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={form.current_value}
                  onChange={(event) => updateField("current_value", event.target.value)}
                  required
                />
              </label>

              <label>
                Unidade
                <input
                  value={form.unit}
                  onChange={(event) => updateField("unit", event.target.value)}
                  maxLength={50}
                  placeholder="%, tarefas, pontos..."
                />
              </label>
            </div>

            <div className="goals-form__grid">
              <label>
                Data inicial
                <input
                  type="date"
                  value={form.start_date}
                  onChange={(event) => updateField("start_date", event.target.value)}
                />
              </label>

              <label>
                Prazo final
                <input
                  type="date"
                  value={form.due_date}
                  onChange={(event) => updateField("due_date", event.target.value)}
                />
              </label>
            </div>

            <button type="submit" disabled={saving || loading || employees.length === 0}>
              {saving ? "Salvando..." : "Cadastrar meta"}
            </button>

            {!loading && employees.length === 0 && (
              <p className="goals-page__hint">
                Nenhum colaborador encontrado. Cadastre um colaborador antes de criar uma meta.
              </p>
            )}
          </form>
        </section>
      )}

      <section className="goals-page__panel">
        <div className="goals-page__list-header">
          <div>
            <h2>Metas cadastradas</h2>
            <p>{goals.length} meta(s) encontrada(s)</p>
          </div>
          <button type="button" className="goals-page__secondary" onClick={loadData}>
            Atualizar
          </button>
        </div>

        {loading ? (
          <p>Carregando metas...</p>
        ) : goals.length === 0 ? (
          <p className="goals-page__empty">Ainda não há metas cadastradas.</p>
        ) : (
          <div className="goals-list">
            {goals.map((goal) => {
              const employee = employees.find((item) => item.id === goal.employee_id);
              const progress = formatProgress(goal);

              return (
                <article className="goal-card" key={goal.id}>
                  <div className="goal-card__top">
                    <div>
                      <h3>{goal.title}</h3>
                      <p>{employee?.full_name ?? "Colaborador não identificado"}</p>
                    </div>
                    <span className={`goal-card__status goal-card__status--${goal.status}`}>
                      {statusLabel(goal.status)}
                    </span>
                  </div>

                  {goal.description && <p>{goal.description}</p>}

                  <div className="goal-card__numbers">
                    <span>
                      Progresso: {formatValue(goal.current_value, goal.unit)} de {formatValue(goal.target_value, goal.unit)}
                    </span>
                    <strong>{progress.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%</strong>
                  </div>

                  <div
                    className="goal-card__progress"
                    role="progressbar"
                    aria-label={`Progresso de ${goal.title}`}
                    aria-valuenow={progress}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    <span style={{ width: `${progress}%` }} />
                  </div>

                  <footer>
                    <span>Prazo: {formatDate(goal.due_date)}</span>
                    <span>Criada em {formatDate(goal.created_at.slice(0, 10))}</span>
                  </footer>

                  <GoalProgress goal={goal} isOwner={goal.employee_id === myId}
                    onRequested={() => reviewed("Progresso enviado para a aprovação do gestor.")}
                    onAccepted={() => reviewed(`Meta "${goal.title}" aceita.`)} />

                  <GoalEditor key={`${goal.id}-${goal.status}-${goal.target_value}`} goal={goal}
                    canUpdate={canUpdate} canDelete={canDelete} onChanged={reviewed} />
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}
