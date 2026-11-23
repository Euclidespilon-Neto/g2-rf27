
import { useEffect, useState, type FormEvent } from "react";
import { listAreas, type Area } from "../api/areas";
import { apiRequest, ApiError } from "../api/client";
import { getOrgChart, type OrgNode } from "../api/people";
import "./EmployeeCreatePage.css";

interface EmployeeCreated {
  id: string;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export function EmployeeCreatePage() {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState<EmployeeCreated | null>(null);
  const [areas, setAreas] = useState<Area[]>([]);
  const [people, setPeople] = useState<OrgNode[]>([]);

  useEffect(() => {
    let active = true;
    listAreas()
      .then((data) => { if (active) setAreas(data); })
      .catch(() => { if (active) setAreas([]); });
    getOrgChart()
      .then((data) => { if (active) setPeople(data); })
      .catch(() => { if (active) setPeople([]); });
    return () => { active = false; };
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setCreated(null);

    const form = event.currentTarget;
    const data = new FormData(form);
    const password = String(data.get("password") ?? "");
    const cpf = String(data.get("cpf") ?? "").trim();
    const fullName = String(data.get("full_name") ?? "").trim();

    if (fullName.length < 2) {
      setError("Informe o nome completo do colaborador.");
      return;
    }

    if (cpf.replace(/\D/g, "").length !== 11) {
      setError("O CPF deve conter 11 dígitos.");
      return;
    }

    if (password.length < 6) {
      setError("A senha deve ter pelo menos 6 caracteres.");
      return;
    }

    if (new TextEncoder().encode(password).length > 72) {
      setError("A senha não pode ultrapassar 72 bytes em UTF-8.");
      return;
    }

    const birthDate = String(data.get("birth_date") ?? "");

    const payload = {
      full_name: fullName,
      email: String(data.get("email") ?? "").trim(),
      cpf,
      password,
      phone: String(data.get("phone") ?? "").trim() || null,
      area_id: String(data.get("area_id") ?? "") || null,
      manager_id: String(data.get("manager_id") ?? "") || null,
      position: String(data.get("position") ?? "").trim() || null,
      birth_date: birthDate || null,
      admission_date: String(data.get("admission_date") ?? "") || null,
    };

    setSubmitting(true);

    try {
      const employee = await apiRequest<EmployeeCreated>(
        "/people/",
        {
          method: "POST",
          body: JSON.stringify(payload),
        },
        { authenticated: true },
      );

      setCreated(employee);
      form.reset();
    } catch (requestError: unknown) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "Não foi possível cadastrar o colaborador.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="app employee-create">
      <main className="employee-create__main">
        <a className="employee-create__back" href="/">
          ← Voltar para a visão geral
        </a>

        <section className="employee-create__card">
          <div className="employee-create__heading">
            <span className="employee-create__eyebrow">
              CULTURE OS · GESTÃO DE PESSOAS
            </span>
            <h1>Novo colaborador</h1>
            <p>
              Cadastre os dados do colaborador para incluí-lo na organização.
            </p>
          </div>

          {created && (
            <div className="employee-create__success" role="status">
              <strong>Colaborador cadastrado com sucesso!</strong>
              <span>
                {created.full_name} · {created.email}
              </span>
              <a href="/">Voltar à visão geral</a>
            </div>
          )}

          {error && (
            <div className="employee-create__error" role="alert">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="employee-create__fields">
              <label className="employee-create__field">
                Nome completo *
                <input
                  name="full_name"
                  type="text"
                  autoComplete="name"
                  minLength={2}
                  maxLength={150}
                  required
                />
              </label>

              <label className="employee-create__field">
                E-mail corporativo *
                <input
                  name="email"
                  type="email"
                  autoComplete="email"
                  maxLength={254}
                  required
                />
              </label>

              <label className="employee-create__field">
                CPF *
                <input
                  name="cpf"
                  type="text"
                  inputMode="numeric"
                  placeholder="000.000.000-00"
                  minLength={11}
                  maxLength={14}
                  required
                />
              </label>

              <label className="employee-create__field">
                Senha inicial *
                <input
                  name="password"
                  type="password"
                  autoComplete="new-password"
                  minLength={6}
                  maxLength={72}
                  required
                />
                <small>Mínimo de 6 caracteres.</small>
              </label>

              <label className="employee-create__field">
                Telefone
                <input
                  name="phone"
                  type="tel"
                  autoComplete="tel"
                  maxLength={30}
                />
              </label>

              <label className="employee-create__field">
                Área
                <select name="area_id" defaultValue="">
                  <option value="">Sem área</option>
                  {areas.map((area) => (
                    <option key={area.id} value={area.id}>{area.name}</option>
                  ))}
                </select>
                {areas.length === 0 && <small>Nenhuma área cadastrada. Crie em Áreas.</small>}
              </label>

              <label className="employee-create__field">
                Supervisor direto
                <select name="manager_id" defaultValue="">
                  <option value="">Sem supervisor</option>
                  {people.map((person) => (
                    <option key={person.id} value={person.id}>{person.full_name}</option>
                  ))}
                </select>
              </label>

              <label className="employee-create__field">
                Cargo
                <input
                  name="position"
                  type="text"
                  maxLength={100}
                  placeholder="Ex.: Analista"
                />
              </label>

              <label className="employee-create__field">
                Data de nascimento
                <input name="birth_date" type="date" />
              </label>

              <label className="employee-create__field">
                Data de admissão
                <input name="admission_date" type="date" max={new Date().toISOString().slice(0, 10)} />
              </label>
            </div>

            <p className="employee-create__required">
              * Campos obrigatórios
            </p>

            <div className="employee-create__actions">
              <a href="/">Cancelar</a>
              <button type="submit" disabled={submitting}>
                {submitting ? "Cadastrando..." : "Cadastrar colaborador"}
              </button>
            </div>
          </form>
        </section>
      </main>

    </div>
  );
}
