import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { formatDateTime } from "./dateTime";
import { DocumentHistory } from "./DocumentHistory";

describe("DocumentHistory", () => {
  it("lê a data da API como UTC", () => {
    const local = new Date(Date.UTC(2026, 10, 10, 14, 0)).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
    expect(formatDateTime("2026-11-10T14:00:00")).toBe(local);
    expect(formatDateTime("2026-11-10T14:00:00Z")).toBe(local);
  });

  it("mostra quem fez cada etapa e o motivo", () => {
    render(<DocumentHistory name="Deploy" reviews={[
      { action: "submitted", stage: "pending_supervisor", comment: null, reviewer_name: "Pedro", created_at: "2026-11-10T09:00:00" },
      { action: "rejected", stage: "pending_supervisor", comment: "Faltou o rollback", reviewer_name: "Juliana", created_at: "2026-11-10T10:00:00" },
    ]} />);

    expect(screen.getByText("Histórico")).toHaveAttribute("aria-label", "Histórico de Deploy");
    expect(screen.getByText("Devolvido").closest("li")).toHaveTextContent("por Juliana");
    expect(screen.getByText("Faltou o rollback")).toBeInTheDocument();
  });
});
