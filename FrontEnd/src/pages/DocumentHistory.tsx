import type { DocumentReview } from "../api/documents";

const ACTIONS: Record<DocumentReview["action"], string> = {
  submitted: "Enviado",
  approved: "Aprovado",
  rejected: "Devolvido",
};

function formatDateTime(value: string) {
  return new Date(value).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

/** Trilha de envio, aprovações e devoluções de um documento. */
export function DocumentHistory({ name, reviews }: { name: string; reviews: DocumentReview[] }) {
  if (reviews.length === 0) return null;
  return (
    <details className="documents-history">
      <summary aria-label={`Histórico de ${name}`}>Histórico</summary>
      <ol>
        {reviews.map((review, index) => (
          <li key={`${review.created_at}-${index}`}>
            <strong>{ACTIONS[review.action]}</strong> por {review.reviewer_name ?? "pessoa removida"} em{" "}
            {formatDateTime(review.created_at)}
            {review.comment && <q>{review.comment}</q>}
          </li>
        ))}
      </ol>
    </details>
  );
}
