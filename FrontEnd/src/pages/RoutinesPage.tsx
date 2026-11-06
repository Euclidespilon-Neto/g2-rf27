import { useEffect, useState, type ComponentProps } from "react";
import { ApiError } from "../api/client";
import { listRoutines, type Routine } from "../api/routines";
import { Icon } from "../components/Icon";
import "./RoutinesPage.css";

type IconName = ComponentProps<typeof Icon>["name"];

const ROUTINE_ICONS: Record<string, IconName> = {
  answer_assessments: "assessment",
  track_goals: "target",
  view_employees: "people",
  create_employees: "plus",
  manage_assessments: "assessment",
  view_nine_box: "grid",
  assess_potential: "grid",
  manage_permissions: "lock",
  manage_areas: "people",
  read_documents: "book",
  read_procedures: "file-text",
  view_org_chart: "tree",
  upload_documents: "plus",
};

function groupByCategory(routines: Routine[]) {
  const groups = new Map<string, Routine[]>();
  for (const routine of routines) {
    groups.set(routine.group, [...(groups.get(routine.group) ?? []), routine]);
  }
  return [...groups];
}

export function RoutinesPage() {
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    listRoutines()
      .then((data) => {
        if (active) {
          setRoutines(data.routines);
          setError("");
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof ApiError ? requestError.message : "Não foi possível carregar suas rotinas.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [attempt]);

  function retry() {
    setLoading(true);
    setAttempt((value) => value + 1);
  }

  return (
    <main className="routines-page">
      <span className="routines-page__eyebrow">ROTINAS</span>
      <h1>Minhas rotinas</h1>
      <p className="routines-page__intro">
        {loading ? "Carregando suas rotinas..."
          : error ? "Rotinas liberadas para o seu perfil."
          : `Você tem ${routines.length} ${routines.length === 1 ? "rotina liberada" : "rotinas liberadas"}.`}
      </p>

      {error && !loading && (
        <div className="routines-page__error" role="alert">
          <span>{error}</span>
          <button type="button" onClick={retry}>Tentar novamente</button>
        </div>
      )}

      {!loading && !error && routines.length === 0 && (
        <p className="routines-page__empty">Nenhuma rotina liberada para o seu perfil.</p>
      )}

      {!loading && !error && groupByCategory(routines).map(([group, items]) => (
        <section key={group} className="routines-page__group" aria-label={group}>
          <h2>{group}</h2>
          <div className="routines-page__grid">
            {items.map((routine) => (
              <a key={routine.key} className="routine-card" href={routine.href}>
                <span className="routine-card__icon"><Icon name={ROUTINE_ICONS[routine.key] ?? "target"} /></span>
                <strong>{routine.name}</strong>
                <small>{routine.description}</small>
              </a>
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}
