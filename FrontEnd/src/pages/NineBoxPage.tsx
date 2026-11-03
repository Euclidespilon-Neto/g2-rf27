import { useEffect, useState } from "react";

import { getCurrentUser } from "../api/auth";
import { apiRequest } from "../api/client";
import { getMyPermissions } from "../api/permissions";
import {
  createPotential,
  getNineBox,
  listNineBox,
  NINE_BOX_GRID,
  type NineBoxEntry,
} from "../api/assessments";
import type { EmployeeOption } from "./AssessmentAdminPanel";
import "./GoalsPage.css";
import "./NineBoxPage.css";

const MISSING_LABELS: Record<string, string> = {
  okr: "metas (OKR)",
  avaliacao_360: "Avaliação 360° concluída",
  potencial: "avaliação de potencial",
};

const POTENTIAL_FIELDS = [
  { name: "learning_agility", label: "Agilidade de aprendizado" },
  { name: "leadership", label: "Liderança" },
  { name: "ambition", label: "Ambição" },
] as const;

const initialPotential = { learning_agility: 3, leadership: 3, ambition: 3 };

function formatAxis(value: number | null): string {
  return value === null
    ? "—"
    : value.toLocaleString("pt-BR", { maximumFractionDigits: 1 });
}

interface PageData {
  canAssess: boolean;
  entries: NineBoxEntry[];
  employees: EmployeeOption[];
}

async function fetchPageData(): Promise<PageData> {
  const [me, permissions] = await Promise.all([getCurrentUser(), getMyPermissions()]);
  const canViewAll = permissions.includes("nine_box.view");
  const canAssess = permissions.includes("potential.create");
  const [entries, employees] = await Promise.all([
    canViewAll
      ? listNineBox()
      : getNineBox(me.user.user_id).then((entry) => [entry]),
    apiRequest<EmployeeOption[]>("/people/", {}, { authenticated: true }),
  ]);

  return { canAssess, entries, employees };
}

export function NineBoxPage() {
  const [data, setData] = useState<PageData>({
    canAssess: false,
    entries: [],
    employees: [],
  });
  const [employeeId, setEmployeeId] = useState("");
  const [potential, setPotential] = useState(initialPotential);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loadAttempt, setLoadAttempt] = useState(0);
  const { canAssess, entries, employees } = data;

  useEffect(() => {
    let isActive = true;

    fetchPageData()
      .then((result) => {
        if (isActive) {
          setData(result);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (isActive) {
          setError(
            err instanceof Error
              ? err.message
              : "Não foi possível carregar o 9-Box.",
          );
          setLoading(false);
        }
      });

    return () => {
      isActive = false;
    };
  }, [loadAttempt]);

  function employeeName(id: string): string {
    return employees.find((item) => item.id === id)?.full_name ?? "Colaborador";
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);

    try {
      await createPotential(employeeId, potential);
      setSuccess("Potencial registrado.");
      setPotential(initialPotential);
      setLoadAttempt((attempt) => attempt + 1);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível registrar o potencial.",
      );
    } finally {
      setSaving(false);
    }
  }

  const incomplete = entries.filter((entry) => !entry.quadrant);

  return (
    <main className="goals-page">
      <header className="goals-page__header">
        <a className="goals-page__back" href="/">
          ← Voltar para o início
        </a>
        <h1>9-Box</h1>
        <p>Desempenho (eixo X) cruzado com potencial (eixo Y).</p>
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

      <section className="goals-page__panel">
        <h2>Matriz</h2>
        {loading ? (
          <p>Carregando 9-Box...</p>
        ) : (
          <div className="nine-box">
            <span className="nine-box__axis nine-box__axis--y">Potencial →</span>
            <div className="nine-box__grid">
              {NINE_BOX_GRID.flat().map((quadrant) => (
                <div className="nine-box__cell" key={quadrant}>
                  <strong>{quadrant}</strong>
                  {entries
                    .filter((entry) => entry.quadrant === quadrant)
                    .map((entry) => (
                      <span key={entry.employee_id}>
                        {employeeName(entry.employee_id)}
                        <small>
                          X {formatAxis(entry.performance_x)} · Y{" "}
                          {formatAxis(entry.potential_y)}
                        </small>
                      </span>
                    ))}
                </div>
              ))}
            </div>
            <span className="nine-box__axis">Desempenho →</span>
          </div>
        )}
      </section>

      {incomplete.length > 0 && (
        <section className="goals-page__panel">
          <h2>Sem posição na matriz</h2>
          <ul className="nine-box__missing">
            {incomplete.map((entry) => (
              <li key={entry.employee_id}>
                <strong>{employeeName(entry.employee_id)}</strong>
                <span>
                  Falta:{" "}
                  {entry.missing
                    .map((item) => MISSING_LABELS[item] ?? item)
                    .join(", ")}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {canAssess && (
        <section className="goals-page__panel">
          <h2>Registrar potencial</h2>
          <form className="goals-form" onSubmit={handleSubmit}>
            <label>
              Colaborador
              <select
                value={employeeId}
                onChange={(event) => setEmployeeId(event.target.value)}
                required
              >
                <option value="">Selecione um colaborador</option>
                {employees.map((employee) => (
                  <option key={employee.id} value={employee.id}>
                    {employee.full_name}
                  </option>
                ))}
              </select>
            </label>

            <div className="goals-form__grid">
              {POTENTIAL_FIELDS.map((field) => (
                <label key={field.name}>
                  {field.label}
                  <select
                    value={potential[field.name]}
                    onChange={(event) =>
                      setPotential((current) => ({
                        ...current,
                        [field.name]: Number(event.target.value),
                      }))
                    }
                  >
                    {[1, 2, 3, 4, 5].map((value) => (
                      <option key={value} value={value}>
                        {value}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>

            <button type="submit" disabled={saving}>
              {saving ? "Salvando..." : "Registrar potencial"}
            </button>
          </form>
        </section>
      )}
    </main>
  );
}
