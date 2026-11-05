import { useState } from "react";
import { approveProgress, rejectProgress, type ProgressRequest } from "../api/goals";
import { errorText, formatDateTime, formatValue } from "./goalFormat";

interface ApprovalsProps {
  requests: ProgressRequest[];
  onReviewed: (message: string) => void;
}

function Approval({ request, onReviewed }: { request: ProgressRequest; onReviewed: ApprovalsProps["onReviewed"] }) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const progress = request.target_value > 0
    ? Math.min(100, (request.requested_value / request.target_value) * 100)
    : 0;

  async function decide(approve: boolean) {
    setBusy(true);
    setError("");
    try {
      if (approve) {
        await approveProgress(request.id);
        onReviewed(`Progresso de ${request.employee_name} aprovado.`);
      } else {
        await rejectProgress(request.id, reason.trim());
        onReviewed(`Progresso de ${request.employee_name} recusado.`);
      }
    } catch (err) {
      setError(errorText(err, "Não foi possível revisar o pedido."));
      setBusy(false);
    }
  }

  return (
    <li className="goal-approval" aria-label={`Progresso de ${request.employee_name} em ${request.goal_title}`}>
      <div className="goal-approval__info">
        <strong>{request.employee_name}</strong>
        <span>{request.goal_title}</span>
        <p className="goal-approval__values">
          {formatValue(request.previous_value, request.unit)} → <b>{formatValue(request.requested_value, request.unit)}</b>
          {" "}de {formatValue(request.target_value, request.unit)}
          {" "}({progress.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%)
        </p>
        {request.note && <p className="goal-approval__note">“{request.note}”</p>}
        <small>Informado em {formatDateTime(request.created_at)}</small>
      </div>

      {rejecting ? (
        <div className="goal-approval__reject">
          <label>
            Motivo da recusa
            <textarea value={reason} rows={2} maxLength={500} placeholder="Explique o que falta para aprovar"
              onChange={(event) => setReason(event.target.value)} />
          </label>
          <div className="goal-progress__buttons">
            <button type="button" className="goal-approval__danger" disabled={busy || reason.trim().length < 3}
              onClick={() => void decide(false)}>
              Confirmar recusa
            </button>
            <button type="button" className="goals-page__secondary" disabled={busy} onClick={() => setRejecting(false)}>
              Voltar
            </button>
          </div>
        </div>
      ) : (
        <div className="goal-progress__buttons">
          <button type="button" disabled={busy} onClick={() => void decide(true)}>Aprovar</button>
          <button type="button" className="goals-page__secondary" disabled={busy} onClick={() => setRejecting(true)}>
            Recusar
          </button>
        </div>
      )}
      {error && <p className="goal-progress__notice goal-progress__notice--rejected" role="alert">{error}</p>}
    </li>
  );
}

/** Pedidos de progresso da equipe esperando a aprovação do gestor. */
export function ProgressApprovals({ requests, onReviewed }: ApprovalsProps) {
  if (requests.length === 0) return null;
  return (
    <section className="goals-page__panel goal-approvals" aria-label="Aprovações pendentes">
      <h2>Aprovações pendentes <span className="goal-approvals__count">{requests.length}</span></h2>
      <p className="goals-page__hint">Progresso informado pela sua equipe. O valor só entra na meta e no 9-Box depois de aprovado.</p>
      <ul>
        {requests.map((request) => (
          <Approval key={request.id} request={request} onReviewed={onReviewed} />
        ))}
      </ul>
    </section>
  );
}
