import { useEffect, useState } from "react";
import { ApiError } from "../api/client";
import {
  OCCURRENCE_TYPE_LABELS,
  createOccurrence,
  deleteOccurrence,
  getMonthSummary,
  listOccurrences,
  updateOccurrence,
  type AttendanceSummaryRow,
  type Occurrence,
  type OccurrenceInput,
} from "../api/attendance";
import { useCurrentUser } from "../hooks/useCurrentUser";
import { usePermissions } from "../hooks/usePermissions";
import { AttendanceForm } from "./AttendanceForm";
import { formatDay, todayIso } from "./dateTime";
import "./AttendancePage.css";

const hoursText = (value: number) => `${value.toLocaleString("pt-BR")} h`;
const percentText = (value: number | null) =>
  value === null ? "Sem carga horária" : `${value.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 2 })}%`;

function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

export function AttendancePage() {
  const user = useCurrentUser();
  const permissions = usePermissions();
  const [month, setMonth] = useState(() => todayIso().slice(0, 7));
  const [rows, setRows] = useState<AttendanceSummaryRow[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [occurrences, setOccurrences] = useState<Occurrence[] | null>(null);
  const [editing, setEditing] = useState<Occurrence | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [reloadKey, setReloadKey] = useState(0);

  const isHr = ["admin", "hr", "rh"].includes(user?.role.toLowerCase() ?? "");
  const canCreate = isHr && (permissions?.has("attendance.create") ?? false);
  const canUpdate = isHr && (permissions?.has("attendance.update") ?? false);
  const canDelete = isHr && (permissions?.has("attendance.delete") ?? false);
  // Começa pela própria pessoa até alguém ser escolhido no resumo.
  const personId = selectedId || user?.id || "";
  const selected = rows?.find((row) => row.employee_id === personId) ?? null;

  useEffect(() => {
    let active = true;
    getMonthSummary(month)
      .then((result) => { if (active) setRows(result); })
      .catch((err: unknown) => {
        if (active) {
          setRows([]);
          setError(errorText(err, "Não foi possível carregar a presença do mês."));
        }
      });
    return () => { active = false; };
  }, [month, reloadKey]);

  useEffect(() => {
    if (!personId) return;
    let active = true;
    listOccurrences(personId, month)
      .then((result) => { if (active) setOccurrences(result); })
      .catch((err: unknown) => {
        if (!active) return;
        setOccurrences([]);
        setError(errorText(err, "Não foi possível carregar as ocorrências."));
      });
    return () => { active = false; };
  }, [personId, month, reloadKey]);

  function refresh(text: string) {
    setEditing(null);
    setError("");
    setMessage(text);
    setReloadKey((key) => key + 1);
  }

  async function handleSubmit(employeeId: string, input: OccurrenceInput) {
    setMessage("");
    try {
      if (editing) {
        await updateOccurrence(editing.id, input);
        refresh("Ocorrência alterada.");
      } else {
        const created = await createOccurrence(employeeId, input);
        if (created.occurrence_date.slice(0, 7) === month) setSelectedId(employeeId);
        refresh(`Ocorrência lançada para ${created.employee_name ?? "o colaborador"}.`);
      }
    } catch (err) {
      setError(errorText(err, "Não foi possível salvar a ocorrência."));
    }
  }

  async function handleDelete(occurrence: Occurrence) {
    if (!window.confirm(`Excluir a ocorrência de ${formatDay(occurrence.occurrence_date)}?`)) return;
    try {
      await deleteOccurrence(occurrence.id);
      refresh("Ocorrência excluída.");
    } catch (err) {
      setError(errorText(err, "Não foi possível excluir a ocorrência."));
    }
  }

  const people = (rows ?? [])
    .filter((row) => row.employee_id !== user?.id)
    .map((row) => ({ id: row.employee_id, name: row.employee_name }));
  const isOwn = personId === user?.id;

  return (
    <main className="attendance-page">
      <span className="attendance-page__eyebrow">PRESENÇA E DISCIPLINA</span>
      <h1>Presença</h1>
      <p className="attendance-page__intro">
        Faltas, atrasos e atestados de cada mês. Você vê a sua presença e a da equipe abaixo de você no organograma.
      </p>

      {error && <p className="attendance-page__notice attendance-page__notice--error" role="alert">{error}</p>}
      {message && <p className="attendance-page__notice attendance-page__notice--success" role="status">{message}</p>}

      <label className="attendance-page__month">
        Mês
        <input type="month" value={month} max={todayIso().slice(0, 7)} required
          onChange={(event) => {
            if (event.target.value) {
              setRows(null);
              setOccurrences(null);
              setError("");
              setMessage("");
              setMonth(event.target.value);
            }
          }} />
      </label>

      <div className="attendance-page__layout">
        <section className="attendance-panel" aria-label="Resumo do mês">
          <h2>Resumo do mês</h2>
          {!rows ? <p className="attendance-page__empty">Carregando...</p> : rows.length === 0 ? (
            <p className="attendance-page__empty">{error ? "Não foi possível mostrar o resumo do mês." : "Nenhum colaborador disponível para este mês."}</p>
          ) : (
            <div className="attendance-table__wrapper">
              <table className="attendance-table">
                <thead>
                  <tr>
                    <th scope="col">Pessoa</th>
                    <th scope="col">Previstas</th>
                    <th scope="col">Faltas</th>
                    <th scope="col">Atrasos</th>
                    <th scope="col">Absenteísmo</th>
                    <th scope="col"><span className="attendance-table__sr">Ações</span></th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.employee_id} className={row.employee_id === personId ? "attendance-table__selected" : undefined}>
                      <th scope="row">
                        <strong>{row.employee_name}</strong>
                        {row.area_name && <small>{row.area_name}</small>}
                      </th>
                      <td>{row.planned_hours === null ? "—" : hoursText(row.planned_hours)}</td>
                      <td>
                        {hoursText(row.absence_hours)}
                        {row.absence_hours > 0 && (
                          <small>
                            {row.unjustified_absence_hours > 0
                              ? `${hoursText(row.unjustified_absence_hours)} sem justificativa`
                              : "todas justificadas"}
                          </small>
                        )}
                      </td>
                      <td>{hoursText(row.lateness_hours)}</td>
                      <td>{percentText(row.absenteeism_percentage)}</td>
                      <td>
                        <button type="button" aria-label={`Ver ocorrências de ${row.employee_name}`}
                          aria-pressed={row.employee_id === personId}
                          onClick={() => { setSelectedId(row.employee_id); setEditing(null); }}>
                          Ver
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {selected && (
          <section className="attendance-panel" aria-label={`Ocorrências de ${selected.employee_name}`}>
            <h2>Ocorrências de {selected.employee_name}</h2>
            {!occurrences ? <p className="attendance-page__empty">Carregando...</p>
              : occurrences.length === 0 ? <p className="attendance-page__empty">Nenhuma ocorrência neste mês.</p> : (
                <ul className="attendance-list">
                  {occurrences.map((occurrence) => {
                    const day = formatDay(occurrence.occurrence_date);
                    return (
                      <li key={occurrence.id}>
                        <div>
                          <strong>{day} · {OCCURRENCE_TYPE_LABELS[occurrence.occurrence_type]} · {hoursText(occurrence.duration_hours)}</strong>
                          <span className={`attendance-badge attendance-badge--${occurrence.is_justified ? "ok" : "warn"}`}>
                            {occurrence.is_justified ? "Justificada" : "Sem justificativa"}
                          </span>
                          {occurrence.notes && <p>{occurrence.notes}</p>}
                          {occurrence.registered_by_name && <small>Lançada por {occurrence.registered_by_name}</small>}
                        </div>
                        {!isOwn && (canUpdate || canDelete) && (
                          <div className="attendance-list__actions">
                            {canUpdate && (
                              <button type="button" aria-label={`Alterar ocorrência de ${day}`}
                                onClick={() => { setEditing(occurrence); setMessage(""); }}>Alterar</button>
                            )}
                            {canDelete && (
                              <button type="button" className="attendance-list__danger"
                                aria-label={`Excluir ocorrência de ${day}`}
                                onClick={() => void handleDelete(occurrence)}>Excluir</button>
                            )}
                          </div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
          </section>
        )}

        {(canCreate || editing) && (
          <AttendanceForm key={editing?.id ?? `new-${personId}`} people={people}
            defaultEmployeeId={isOwn ? "" : personId} editing={editing}
            onSubmit={handleSubmit} onCancel={() => setEditing(null)} />
        )}
      </div>
    </main>
  );
}
