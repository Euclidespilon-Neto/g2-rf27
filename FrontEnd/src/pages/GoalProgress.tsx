import { useState, type FormEvent } from "react";
import { acceptGoal, getGoalHistory, requestProgress, type Goal, type ProgressRequest } from "../api/goals";
import { PROGRESS_STATUS_LABELS, errorText, formatDateTime, formatValue } from "./goalFormat";

interface GoalProgressProps {
  goal: Goal;
  isOwner: boolean;
  onRequested: () => void;
  onAccepted?: () => void;
}

/** Pedido aguardando ou recusado, formulário do dono e histórico da meta. */
export function GoalProgress({ goal, isOwner, onRequested, onAccepted }: GoalProgressProps) {
  const latest = goal.latest_request ?? null;
  const pending = latest?.status === "pending";
  const [formOpen, setFormOpen] = useState(false);
  const [value, setValue] = useState(String(goal.current_value));
  const [note, setNote] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState<ProgressRequest[] | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);

  const accepted = Boolean(goal.accepted_at);
  const canAsk = isOwner && accepted && goal.status !== "cancelled" && !pending;

  async function accept() {
    const agreement = `Aceitar a meta "${goal.title}"? Alvo: ${formatValue(goal.target_value, goal.unit)}`
      + `${goal.due_date ? `, prazo ${formatDateTime(`${goal.due_date}T12:00:00`)}` : ""}. O aceite fica registrado.`;
    if (!window.confirm(agreement)) return;
    setSending(true);
    setError("");
    try {
      await acceptGoal(goal.id);
      onAccepted?.();
    } catch (err) {
      setError(errorText(err, "Não foi possível aceitar a meta."));
    } finally {
      setSending(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    setError("");
    try {
      await requestProgress(goal.id, Number(value), note.trim() || null);
      setFormOpen(false);
      setNote("");
      setHistory(null);
      onRequested();
    } catch (err) {
      setError(errorText(err, "Não foi possível enviar o progresso."));
    } finally {
      setSending(false);
    }
  }

  async function toggleHistory() {
    const opening = !historyOpen;
    setHistoryOpen(opening);
    if (opening && history === null) {
      try {
        setHistory(await getGoalHistory(goal.id));
      } catch (err) {
        setError(errorText(err, "Não foi possível carregar o histórico."));
      }
    }
  }

  return (
    <div className="goal-progress">
      {!accepted && goal.status !== "cancelled" && (
        <div className="goal-progress__notice goal-progress__notice--accept">
          {isOwner ? (
            <>
              <span>Aguardando seu aceite. A meta só vale e recebe progresso depois que você aceitar.</span>
              <button type="button" disabled={sending} onClick={() => void accept()}>Aceitar meta</button>
            </>
          ) : (
            <span>Aguardando aceite do colaborador. Ainda não conta no 9-Box.</span>
          )}
        </div>
      )}
      {accepted && goal.accepted_at && (
        <small className="goal-progress__accepted">Meta aceita em {formatDateTime(goal.accepted_at)}.</small>
      )}
      {pending && latest && (
        <p className="goal-progress__notice goal-progress__notice--pending" role="status">
          Aguardando aprovação do gestor: {formatValue(latest.requested_value, goal.unit)}
          {" "}(informado em {formatDateTime(latest.created_at)}).
        </p>
      )}
      {latest?.status === "rejected" && (
        <p className="goal-progress__notice goal-progress__notice--rejected">
          Último progresso recusado por {latest.reviewer_name ?? "gestor"}: {latest.review_comment}
        </p>
      )}

      <div className="goal-progress__actions">
        {canAsk && !formOpen && (
          <button type="button" className="goals-page__secondary" onClick={() => setFormOpen(true)}>
            Informar progresso
          </button>
        )}
        <button type="button" className="goal-progress__link" aria-expanded={historyOpen}
          onClick={() => void toggleHistory()}>
          {historyOpen ? "Ocultar histórico" : "Ver histórico"}
        </button>
      </div>

      {formOpen && (
        <form className="goal-progress__form" onSubmit={submit} aria-label={`Informar progresso de ${goal.title}`}>
          <label>
            Novo valor{goal.unit ? ` (${goal.unit})` : ""}
            <input type="number" min="0" step="any" value={value} required
              onChange={(event) => setValue(event.target.value)} />
          </label>
          <label>
            Observação para o gestor
            <input value={note} maxLength={500} placeholder="O que foi entregue"
              onChange={(event) => setNote(event.target.value)} />
          </label>
          <div className="goal-progress__buttons">
            <button type="submit" disabled={sending || value === ""}>
              {sending ? "Enviando..." : "Enviar para aprovação"}
            </button>
            <button type="button" className="goals-page__secondary" onClick={() => setFormOpen(false)}>
              Cancelar
            </button>
          </div>
        </form>
      )}

      {error && <p className="goal-progress__notice goal-progress__notice--rejected" role="alert">{error}</p>}

      {historyOpen && history !== null && (
        history.length === 0 ? (
          <p className="goals-page__empty">Nenhum progresso informado ainda.</p>
        ) : (
          <ol className="goal-progress__history" aria-label={`Histórico de ${goal.title}`}>
            {history.map((item) => (
              <li key={item.id}>
                <span className={`goal-progress__badge goal-progress__badge--${item.status}`}>
                  {PROGRESS_STATUS_LABELS[item.status]}
                </span>
                <strong>
                  {formatValue(item.previous_value, goal.unit)} → {formatValue(item.requested_value, goal.unit)}
                </strong>
                <small>
                  Informado em {formatDateTime(item.created_at)}
                  {item.reviewed_at && ` · ${item.status === "approved" ? "aprovado" : "recusado"} por ${item.reviewer_name} em ${formatDateTime(item.reviewed_at)}`}
                </small>
                {item.note && <small>“{item.note}”</small>}
                {item.review_comment && <small>Gestor: {item.review_comment}</small>}
              </li>
            ))}
          </ol>
        )
      )}
    </div>
  );
}
