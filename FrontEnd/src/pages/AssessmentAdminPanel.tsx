import { useState } from "react";

import {
  closeAssessment,
  createAssessment,
  createQuestion,
  getAssessmentResults,
  STATUS_LABELS,
  type Assessment,
  type AssessmentResults,
  type LikertQuestion,
  type Perspective,
} from "../api/assessments";
import { AssessmentResultsCard } from "./AssessmentResultsCard";

export interface EmployeeOption {
  id: string;
  full_name: string;
}

export interface AdminPermissions {
  manageQuestions: boolean;
  openCycles: boolean;
  closeCycles: boolean;
  seeAll: boolean;
}

interface AssessmentAdminPanelProps {
  can: AdminPermissions;
  assessments: Assessment[];
  employees: EmployeeOption[];
  questions: LikertQuestion[];
  onChange: () => void;
}

const ROLE_OPTIONS: { value: Perspective | ""; label: string }[] = [
  { value: "", label: "Não participa" },
  { value: "manager", label: "Gestor" },
  { value: "peer", label: "Par" },
  { value: "subordinate", label: "Liderado" },
];

export function AssessmentAdminPanel({
  can,
  assessments,
  employees,
  questions,
  onChange,
}: AssessmentAdminPanelProps) {
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [includeSelf, setIncludeSelf] = useState(true);
  const [roles, setRoles] = useState<Record<string, Perspective | "">>({});
  const [results, setResults] = useState<Record<string, AssessmentResults>>({});
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<void>, message: string) {
    setError("");
    setSuccess("");
    setBusy(true);

    try {
      await action();
      setSuccess(message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível concluir.");
    } finally {
      setBusy(false);
    }
  }

  function handleCreateQuestion(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      await createQuestion(title.trim(), category.trim());
      setTitle("");
      setCategory("");
      onChange();
    }, "Pergunta cadastrada.");
  }

  function handleCreateAssessment(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const participants = Object.entries(roles).flatMap(([id, role]) =>
      role && id !== employeeId
        ? [{ evaluator_id: id, feedback_type: role }]
        : [],
    );
    if (includeSelf) {
      participants.push({ evaluator_id: employeeId, feedback_type: "self" });
    }

    void run(async () => {
      await createAssessment({ employee_id: employeeId, participants });
      setRoles({});
      setEmployeeId("");
      onChange();
    }, "Avaliação aberta.");
  }

  function handleClose(id: string) {
    void run(async () => {
      await closeAssessment(id);
      onChange();
    }, "Avaliação encerrada.");
  }

  function handleResults(id: string) {
    void run(async () => {
      const data = await getAssessmentResults(id);
      setResults((current) => ({ ...current, [id]: data }));
    }, "");
  }

  const hasParticipants =
    includeSelf || Object.values(roles).some((role) => role);

  return (
    <>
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

      {can.manageQuestions && (
        <section className="goals-page__panel">
          <h2>Perguntas da avaliação</h2>
          {questions.length === 0 ? (
            <p className="goals-page__empty">Nenhuma pergunta cadastrada.</p>
          ) : (
            <ol className="assessment-list">
              {questions.map((question) => (
                <li key={question.id}>{question.title}</li>
              ))}
            </ol>
          )}

          <form className="goals-form" onSubmit={handleCreateQuestion}>
            <div className="goals-form__grid">
              <label>
                Pergunta
                <input
                  value={title}
                  onChange={(event) => setTitle(event.target.value)}
                  required
                  placeholder="Ex.: Comunica-se com clareza?"
                />
              </label>
              <label>
                Categoria
                <input
                  value={category}
                  onChange={(event) => setCategory(event.target.value)}
                  placeholder="Ex.: Comunicação"
                />
              </label>
            </div>
            <button type="submit" disabled={busy}>
              Adicionar pergunta
            </button>
          </form>
        </section>
      )}

      {can.openCycles && (
        <section className="goals-page__panel">
          <h2>Abrir avaliação</h2>
          <form className="goals-form" onSubmit={handleCreateAssessment}>
            <label>
              Colaborador avaliado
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

            <label className="assessment-check">
              <input
                type="checkbox"
                checked={includeSelf}
                onChange={(event) => setIncludeSelf(event.target.checked)}
              />
              Incluir autoavaliação
            </label>

            {employees
              .filter((employee) => employee.id !== employeeId)
              .map((employee) => (
                <label key={employee.id}>
                  {employee.full_name}
                  <select
                    value={roles[employee.id] ?? ""}
                    onChange={(event) =>
                      setRoles((current) => ({
                        ...current,
                        [employee.id]: event.target.value as Perspective | "",
                      }))
                    }
                  >
                    {ROLE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
              ))}

            <button
              type="submit"
              disabled={busy || !employeeId || !hasParticipants}
            >
              Abrir avaliação
            </button>
          </form>
        </section>
      )}

      {(can.seeAll || can.closeCycles) && (
        <section className="goals-page__panel">
          <h2>Avaliações abertas e concluídas</h2>
          {assessments.length === 0 ? (
            <p className="goals-page__empty">Nenhuma avaliação aberta.</p>
          ) : (
            <div className="goals-list">
              {assessments.map((assessment) => {
                const employee = employees.find(
                  (item) => item.id === assessment.employee_id,
                );

                return (
                  <article className="goal-card" key={assessment.id}>
                    <div className="goal-card__top">
                      <h3>{employee?.full_name ?? "Colaborador não identificado"}</h3>
                      <span className="goal-card__status">
                        {STATUS_LABELS[assessment.status]}
                      </span>
                    </div>

                    {results[assessment.id] && (
                      <AssessmentResultsCard results={results[assessment.id]} />
                    )}

                    <div className="assessment-actions">
                      {can.seeAll && (
                        <button
                          type="button"
                          className="goals-page__secondary"
                          disabled={busy}
                          onClick={() => handleResults(assessment.id)}
                        >
                          Ver notas
                        </button>
                      )}
                      {can.closeCycles && assessment.status !== "completed" && (
                        <button
                          type="button"
                          className="goals-page__secondary"
                          disabled={busy}
                          onClick={() => handleClose(assessment.id)}
                        >
                          Encerrar
                        </button>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>
      )}
    </>
  );
}
