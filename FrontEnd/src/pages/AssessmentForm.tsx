import { useEffect, useState } from "react";

import {
  finalizeAssessment,
  listMyResponses,
  PERSPECTIVE_LABELS,
  saveResponse,
  type LikertQuestion,
  type PendingAssessment,
} from "../api/assessments";

const SCALE = [1, 2, 3, 4, 5];

interface AssessmentFormProps {
  assessment: PendingAssessment;
  questions: LikertQuestion[];
  onCancel: () => void;
  onSent: () => void;
}

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

export function AssessmentForm({
  assessment,
  questions,
  onCancel,
  onSent,
}: AssessmentFormProps) {
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const id = assessment.assessment_id;

  useEffect(() => {
    let isActive = true;

    listMyResponses(id)
      .then((rows) => {
        if (isActive) {
          setAnswers(
            Object.fromEntries(
              rows.map((row) => [row.question_id, row.score_value]),
            ),
          );
        }
      })
      .catch((err: unknown) => {
        if (isActive) {
          setError(errorMessage(err, "Não foi possível carregar suas respostas."));
        }
      });

    return () => {
      isActive = false;
    };
  }, [id]);

  const pendingCount = questions.filter(
    (question) => question.is_required && answers[question.id] === undefined,
  ).length;

  async function handleAnswer(questionId: string, value: number) {
    const previous = answers[questionId];
    setError("");
    setAnswers((current) => ({ ...current, [questionId]: value }));

    try {
      await saveResponse(id, questionId, value);
    } catch (err) {
      setAnswers((current) => {
        const restored = { ...current };
        if (previous === undefined) {
          delete restored[questionId];
        } else {
          restored[questionId] = previous;
        }
        return restored;
      });
      setError(errorMessage(err, "Não foi possível salvar a resposta."));
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSending(true);

    try {
      await finalizeAssessment(id);
      onSent();
    } catch (err) {
      setError(errorMessage(err, "Não foi possível enviar a avaliação."));
      setSending(false);
    }
  }

  return (
    <section className="goals-page__panel">
      <div className="goals-page__list-header">
        <div>
          <h2>Avaliando: {assessment.employee_name}</h2>
          <p>
            Perspectiva: {PERSPECTIVE_LABELS[assessment.feedback_type]}. 1 =
            discordo totalmente, 5 = concordo totalmente.
          </p>
        </div>
        <button
          type="button"
          className="goals-page__secondary"
          onClick={onCancel}
        >
          Voltar
        </button>
      </div>

      {error && (
        <div className="goals-page__message goals-page__message--error" role="alert">
          {error}
        </div>
      )}

      <form className="goals-form" onSubmit={handleSubmit}>
        {questions.map((question) => (
          <fieldset className="assessment-question" key={question.id}>
            <legend>
              {question.title}
              {!question.is_required && " (opcional)"}
            </legend>
            {question.category && <small>{question.category}</small>}
            <div className="assessment-question__scale">
              {SCALE.map((value) => (
                <label key={value}>
                  <input
                    type="radio"
                    name={question.id}
                    checked={answers[question.id] === value}
                    onChange={() => void handleAnswer(question.id, value)}
                  />
                  {value}
                </label>
              ))}
            </div>
          </fieldset>
        ))}

        {questions.length === 0 && (
          <p className="goals-page__empty">
            O RH ainda não cadastrou perguntas.
          </p>
        )}

        <button type="submit" disabled={sending || pendingCount > 0}>
          {sending ? "Enviando..." : "Enviar avaliação"}
        </button>

        {pendingCount > 0 && (
          <p className="goals-page__hint">
            Faltam {pendingCount} pergunta(s) obrigatória(s).
          </p>
        )}
      </form>
    </section>
  );
}
