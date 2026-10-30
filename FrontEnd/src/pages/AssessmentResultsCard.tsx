import {
  PERSPECTIVE_LABELS,
  type AssessmentResults,
} from "../api/assessments";

function formatScore(value: number): string {
  return `${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;
}

export function AssessmentResultsCard({
  results,
}: {
  results: AssessmentResults;
}) {
  return (
    <div className="assessment-results">
      <p>
        Nota geral:{" "}
        <strong>
          {results.score === null ? "Ainda sem nota" : formatScore(results.score)}
        </strong>
      </p>
      <ul>
        {results.perspectives.map((item) => (
          <li key={item.perspective}>
            <span>
              {PERSPECTIVE_LABELS[item.perspective]} ({item.responses_count}{" "}
              {item.responses_count === 1 ? "resposta" : "respostas"})
            </span>
            <strong>
              {item.average_score === null
                ? "Oculta para preservar o anonimato"
                : formatScore(item.average_score)}
            </strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
