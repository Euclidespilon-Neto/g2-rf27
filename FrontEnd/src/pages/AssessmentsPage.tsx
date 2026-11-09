import { useEffect, useState } from "react";

import { getCurrentUser } from "../api/auth";
import { apiRequest } from "../api/client";
import { getOrgChart } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import {
  getAssessmentResults,
  listAssessments,
  listPendingAssessments,
  listQuestions,
  PERSPECTIVE_LABELS,
  type Assessment,
  type AssessmentResults,
  type LikertQuestion,
  type PendingAssessment,
} from "../api/assessments";
import { AssessmentAdminPanel, type EmployeeOption } from "./AssessmentAdminPanel";
import { AssessmentForm } from "./AssessmentForm";
import { AssessmentResultsCard } from "./AssessmentResultsCard";
import { MyDevelopmentPlan, TeamDevelopmentPlans } from "./DevelopmentPlans";
import { descendantsOf } from "./orgTree";
import "./GoalsPage.css";
import "./AssessmentsPage.css";

interface PageData {
  permissions: string[];
  pending: PendingAssessment[];
  assessments: Assessment[];
  questions: LikertQuestion[];
  employees: EmployeeOption[];
  myResults: AssessmentResults[];
  myId: string;
  // Avaliações cujo plano a pessoa pode montar: a equipe, ou todas com assessments.update.
  planEditableIds: Set<string>;
  names: Record<string, string>;
}

const emptyData: PageData = {
  permissions: [],
  pending: [],
  assessments: [],
  questions: [],
  employees: [],
  myResults: [],
  myId: "",
  planEditableIds: new Set(),
  names: {},
};

async function fetchPageData(): Promise<PageData> {
  const [me, permissions, pending, assessments, questions, employees, orgChart] = await Promise.all([
    getCurrentUser(),
    getMyPermissions(),
    listPendingAssessments(),
    listAssessments(),
    listQuestions(),
    apiRequest<EmployeeOption[]>("/people/", {}, { authenticated: true }),
    getOrgChart(),
  ]);
  const myId = me.user.user_id;
  const planEditableIds = permissions.includes("assessments.update")
    ? new Set(assessments.map((item) => item.employee_id).filter((id) => id !== myId))
    : descendantsOf(orgChart, myId);
  const names = Object.fromEntries(orgChart.map((person) => [person.id, person.full_name]));

  const about = assessments.filter(
    (item) =>
      item.employee_id === me.user.user_id && item.status === "completed",
  );
  const myResults = await Promise.all(
    about.map((item) => getAssessmentResults(item.id)),
  );

  return {
    permissions,
    // Sem permissão de responder, as pendências não podem ser respondidas.
    pending: permissions.includes("assessments.answer") ? pending : [],
    assessments,
    questions: questions.filter((item) => item.is_active),
    employees,
    myResults,
    myId,
    planEditableIds,
    names,
  };
}

export function AssessmentsPage() {
  const [data, setData] = useState(emptyData);
  const [selected, setSelected] = useState<PendingAssessment | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loadAttempt, setLoadAttempt] = useState(0);
  const { permissions, pending, assessments, questions, employees, myResults, myId, planEditableIds, names } = data;
  const can = {
    manageQuestions: permissions.includes("assessment_questions.create"),
    openCycles: permissions.includes("assessments.create"),
    closeCycles: permissions.includes("assessments.update"),
    seeAll: permissions.includes("assessments.view"),
  };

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
              : "Não foi possível carregar as avaliações.",
          );
          setLoading(false);
        }
      });

    return () => {
      isActive = false;
    };
  }, [loadAttempt]);

  function reload() {
    setLoadAttempt((attempt) => attempt + 1);
  }

  function planSaved(message: string) {
    setSuccess(message);
    reload();
  }

  function handleSent() {
    setSelected(null);
    setSuccess("Avaliação enviada com sucesso.");
    reload();
  }

  return (
    <main className="goals-page">
      <header className="goals-page__header">
        <a className="goals-page__back" href="/">
          ← Voltar para o início
        </a>
        <h1>Avaliação 360°</h1>
        <p>Responda suas avaliações e acompanhe os resultados.</p>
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

      {selected ? (
        <AssessmentForm
          key={selected.assessment_id}
          assessment={selected}
          questions={questions}
          onCancel={() => setSelected(null)}
          onSent={handleSent}
        />
      ) : (
        <>
          <section className="goals-page__panel">
            <h2>Avaliações pendentes</h2>
            {loading ? (
              <p>Carregando avaliações...</p>
            ) : pending.length === 0 ? (
              <p className="goals-page__empty">
                Não existem avaliações pendentes.
              </p>
            ) : (
              <div className="goals-list">
                {pending.map((item) => (
                  <article className="goal-card" key={item.assessment_id}>
                    <div className="goal-card__top">
                      <div>
                        <h3>{item.employee_name}</h3>
                        <p>{PERSPECTIVE_LABELS[item.feedback_type]}</p>
                      </div>
                      <button
                        type="button"
                        className="goals-page__secondary"
                        onClick={() => setSelected(item)}
                      >
                        Responder
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          {myResults.length > 0 && (
            <section className="goals-page__panel">
              <h2>Meus resultados</h2>
              {myResults.map((results) => (
                <AssessmentResultsCard
                  key={results.assessment_id}
                  results={results}
                />
              ))}
            </section>
          )}

          <MyDevelopmentPlan assessments={assessments} myId={myId} onSaved={planSaved} />

          <TeamDevelopmentPlans assessments={assessments} editableIds={planEditableIds}
            nameOf={(id) => names[id] ?? "Colaborador"} onSaved={planSaved} />

          {Object.values(can).some(Boolean) && (
            <AssessmentAdminPanel
              can={can}
              assessments={assessments}
              employees={employees}
              questions={questions}
              onChange={reload}
            />
          )}
        </>
      )}
    </main>
  );
}
