import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { getEmployee, updateEmployee, type EmployeeDetail } from "../api/people";

interface EmployeeEditPanelProps {
  employeeId: string;
  onSaved: (employee: EmployeeDetail) => void;
  onClose: () => void;
}

const FIELDS = {
  full_name: "", email: "", cpf: "", phone: "", position: "", birth_date: "", admission_date: "", monthly_working_hours: "",
};

/** Formulário para corrigir os dados cadastrais. Senha e papel não mudam aqui. */
export function EmployeeEditPanel({ employeeId, onSaved, onClose }: EmployeeEditPanelProps) {
  const [form, setForm] = useState(FIELDS);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getEmployee(employeeId)
      .then((employee) => {
        if (!active) return;
        setForm({
          full_name: employee.full_name, email: employee.email, cpf: employee.cpf ?? "",
          phone: employee.phone ?? "", position: employee.position ?? "", birth_date: employee.birth_date ?? "",
          admission_date: employee.admission_date ?? "",
          monthly_working_hours: employee.monthly_working_hours ? String(employee.monthly_working_hours) : "",
        });
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof ApiError ? err.message : "Não foi possível carregar o colaborador.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [employeeId]);

  function update(field: keyof typeof FIELDS, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (form.cpf && form.cpf.replace(/\D/g, "").length !== 11) {
      setError("O CPF deve conter 11 dígitos.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const saved = await updateEmployee(employeeId, {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        ...(form.cpf ? { cpf: form.cpf.trim() } : {}),
        phone: form.phone.trim() || null,
        position: form.position.trim() || null,
        birth_date: form.birth_date || null,
        admission_date: form.admission_date || null,
        monthly_working_hours: form.monthly_working_hours ? Number(form.monthly_working_hours) : null,
      });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível salvar o colaborador.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="employee-edit" aria-label="Editar colaborador">
      <div className="employee-edit__header">
        <h2>Editar colaborador</h2>
        <button type="button" className="employee-edit__close" onClick={onClose} aria-label="Fechar edição">×</button>
      </div>
      {loading ? <p role="status">Carregando...</p> : (
        <form onSubmit={submit} className="employee-edit__form">
          <label>Nome completo<input value={form.full_name} minLength={2} required onChange={(e) => update("full_name", e.target.value)} /></label>
          <label>E-mail<input type="email" value={form.email} required onChange={(e) => update("email", e.target.value)} /></label>
          <label>CPF<input value={form.cpf} placeholder="000.000.000-00" onChange={(e) => update("cpf", e.target.value)} /></label>
          <label>Telefone<input value={form.phone} maxLength={30} onChange={(e) => update("phone", e.target.value)} /></label>
          <label>Cargo<input value={form.position} maxLength={100} onChange={(e) => update("position", e.target.value)} /></label>
          <label>Data de nascimento<input type="date" value={form.birth_date} onChange={(e) => update("birth_date", e.target.value)} /></label>
          <label>Data de admissão<input type="date" value={form.admission_date} max={new Date().toISOString().slice(0, 10)}
            onChange={(e) => update("admission_date", e.target.value)} /></label>
          <label>Carga horária mensal (h)<input type="number" min="1" max="744" step="any" value={form.monthly_working_hours}
            onChange={(e) => update("monthly_working_hours", e.target.value)} /></label>
          <p className="employee-edit__hint">Senha e papel não mudam por aqui. Área e supervisor ficam no organograma.</p>
          <div className="employee-edit__actions">
            <button type="submit" disabled={saving}>{saving ? "Salvando..." : "Salvar alterações"}</button>
            <button type="button" className="employee-edit__secondary" onClick={onClose}>Cancelar</button>
          </div>
        </form>
      )}
      {error && <p className="employee-edit__error" role="alert">{error}</p>}
    </section>
  );
}
