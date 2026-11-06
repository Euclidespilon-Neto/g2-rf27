import { useState, type FormEvent } from "react";
import { deleteGoal, updateGoal, type Goal } from "../api/goals";
import { errorText } from "./goalFormat";

interface GoalEditorProps {
  goal: Goal;
  canUpdate: boolean;
  canDelete: boolean;
  onChanged: (message: string) => void;
}

/** Editar e excluir a meta, para quem tem as permissões. */
export function GoalEditor({ goal, canUpdate, canDelete, onChanged }: GoalEditorProps) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({
    title: goal.title,
    description: goal.description ?? "",
    target_value: String(goal.target_value),
    unit: goal.unit ?? "",
    start_date: goal.start_date ?? "",
    due_date: goal.due_date ?? "",
    cancelled: goal.status === "cancelled",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!canUpdate && !canDelete) return null;

  function update(field: keyof typeof form, value: string | boolean) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (form.start_date && form.due_date && form.due_date < form.start_date) {
      setError("O prazo final não pode ser anterior à data inicial.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await updateGoal(goal.id, {
        title: form.title.trim(),
        description: form.description.trim() || null,
        target_value: Number(form.target_value),
        unit: form.unit.trim() || null,
        start_date: form.start_date || null,
        due_date: form.due_date || null,
        status: form.cancelled ? "cancelled" : "active",
      });
      setEditing(false);
      onChanged(`Meta "${form.title.trim()}" atualizada.`);
    } catch (err) {
      setError(errorText(err, "Não foi possível salvar a meta."));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Excluir a meta "${goal.title}"? O histórico de progresso dela também será apagado.`)) return;
    setBusy(true);
    setError("");
    try {
      await deleteGoal(goal.id);
      onChanged(`Meta "${goal.title}" excluída.`);
    } catch (err) {
      setError(errorText(err, "Não foi possível excluir a meta."));
      setBusy(false);
    }
  }

  return (
    <div className="goal-editor">
      {!editing && (
        <div className="goal-progress__buttons">
          {canUpdate && (
            <button type="button" className="goals-page__secondary" onClick={() => setEditing(true)}>Editar</button>
          )}
          {canDelete && (
            <button type="button" className="goal-approval__danger" disabled={busy} onClick={() => void remove()}>
              Excluir
            </button>
          )}
        </div>
      )}

      {editing && (
        <form className="goals-form goal-editor__form" onSubmit={save} aria-label={`Editar ${goal.title}`}>
          <label>
            Título da meta
            <input value={form.title} minLength={3} maxLength={150} required
              onChange={(event) => update("title", event.target.value)} />
          </label>
          <label>
            Descrição
            <textarea value={form.description} rows={2} onChange={(event) => update("description", event.target.value)} />
          </label>
          <div className="goals-form__grid">
            <label>
              Valor-alvo
              <input type="number" min="0.01" step="any" value={form.target_value} required
                onChange={(event) => update("target_value", event.target.value)} />
            </label>
            <label>
              Unidade
              <input value={form.unit} maxLength={50} onChange={(event) => update("unit", event.target.value)} />
            </label>
            <label>
              Data inicial
              <input type="date" value={form.start_date} onChange={(event) => update("start_date", event.target.value)} />
            </label>
            <label>
              Prazo final
              <input type="date" value={form.due_date} onChange={(event) => update("due_date", event.target.value)} />
            </label>
          </div>
          <label className="goal-editor__check">
            <input type="checkbox" checked={form.cancelled} onChange={(event) => update("cancelled", event.target.checked)} />
            Meta cancelada (não conta no 9-Box e não recebe progresso)
          </label>
          <p className="goals-page__hint">O valor atual não muda aqui: ele vem do progresso aprovado pelo gestor.</p>
          <div className="goal-progress__buttons">
            <button type="submit" disabled={busy}>{busy ? "Salvando..." : "Salvar meta"}</button>
            <button type="button" className="goals-page__secondary" disabled={busy} onClick={() => setEditing(false)}>
              Cancelar
            </button>
          </div>
        </form>
      )}
      {error && <p className="goal-progress__notice goal-progress__notice--rejected" role="alert">{error}</p>}
    </div>
  );
}
