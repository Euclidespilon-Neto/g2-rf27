import { useState, type FormEvent } from "react";
import {
  OCCURRENCE_TYPE_LABELS,
  type Occurrence,
  type OccurrenceInput,
  type OccurrenceType,
} from "../api/attendance";
import { todayIso } from "./dateTime";

export interface PersonOption {
  id: string;
  name: string;
}

interface AttendanceFormProps {
  people: PersonOption[];
  defaultEmployeeId: string;
  /** Ocorrência em edição; sem ela o formulário lança uma nova. */
  editing: Occurrence | null;
  onSubmit: (employeeId: string, input: OccurrenceInput) => Promise<void>;
  onCancel: () => void;
}

/** Lança ou altera uma falta, um atraso ou outra ocorrência. */
export function AttendanceForm({ people, defaultEmployeeId, editing, onSubmit, onCancel }: AttendanceFormProps) {
  const [employeeId, setEmployeeId] = useState(editing?.employee_id ?? defaultEmployeeId);
  const [date, setDate] = useState(editing?.occurrence_date ?? todayIso());
  const [type, setType] = useState<OccurrenceType>(editing?.occurrence_type ?? "absence");
  const [hours, setHours] = useState(String(editing?.duration_hours ?? 8));
  const [justified, setJustified] = useState(editing?.is_justified ?? false);
  const [notes, setNotes] = useState(editing?.notes ?? "");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    try {
      await onSubmit(employeeId, {
        occurrence_date: date,
        occurrence_type: type,
        duration_hours: Number(hours),
        is_justified: justified,
        notes: notes.trim() || null,
      });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="attendance-panel attendance-form" onSubmit={handleSubmit}
      aria-label={editing ? "Alterar ocorrência" : "Lançar ocorrência"}>
      <h2>{editing ? `Alterar ocorrência de ${editing.employee_name ?? ""}` : "Lançar ocorrência"}</h2>
      <label>
        Colaborador
        <select value={employeeId} onChange={(event) => setEmployeeId(event.target.value)}
          disabled={Boolean(editing)} required>
          <option value="" disabled>Escolha</option>
          {people.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
        </select>
      </label>
      <label>
        Data
        <input type="date" value={date} max={todayIso()} onChange={(event) => setDate(event.target.value)} required />
      </label>
      <label>
        Tipo
        <select value={type} onChange={(event) => setType(event.target.value as OccurrenceType)}>
          {Object.entries(OCCURRENCE_TYPE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </label>
      <label>
        Horas
        <input type="number" min="0.25" max="24" step="0.25" value={hours}
          onChange={(event) => setHours(event.target.value)} required />
      </label>
      <label className="attendance-form__check">
        <input type="checkbox" checked={justified} onChange={(event) => setJustified(event.target.checked)} />
        Justificada (atestado, folga combinada)
      </label>
      <label className="attendance-form__notes">
        Observação
        <input value={notes} maxLength={2000} onChange={(event) => setNotes(event.target.value)} />
      </label>
      <div className="attendance-form__actions">
        <button type="submit" disabled={saving || !employeeId}>
          {saving ? "Salvando..." : editing ? "Salvar alteração" : "Lançar"}
        </button>
        {editing && <button type="button" className="attendance-form__secondary" onClick={onCancel}>Cancelar</button>}
      </div>
    </form>
  );
}
