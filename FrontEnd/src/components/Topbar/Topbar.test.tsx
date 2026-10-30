import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listPendingAssessments } from "../../api/assessments";
import { listGoals } from "../../api/goals";
import { Topbar } from "./Topbar";

vi.mock("../../api/assessments", () => ({ listPendingAssessments: vi.fn() }));
vi.mock("../../api/goals", () => ({ listGoals: vi.fn() }));

beforeEach(() => vi.resetAllMocks());

describe("Topbar", () => {
  it("mostra avaliações pendentes e metas próximas com links úteis", async () => {
    const dueDate = new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10);
    vi.mocked(listPendingAssessments).mockResolvedValue([{
      assessment_id: "a1", employee_id: "e1", employee_name: "Ana Souza",
      feedback_type: "peer", status: "planning",
    }]);
    vi.mocked(listGoals).mockResolvedValue([{
      id: "g1", employee_id: "me", title: "Concluir plano", description: null,
      target_value: 1, current_value: 0, unit: null, start_date: null,
      due_date: dueDate, status: "active", created_at: "2026-01-01",
    }]);
    const user = userEvent.setup();
    render(<Topbar title="Visão geral" userId="me" userEmail="ana@example.com" theme="light" onToggleTheme={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByRole("link", { name: /Avaliação de Ana Souza pendente/ })).toHaveAttribute("href", "/assessments");
    expect(screen.getByRole("link", { name: /Meta com prazo próximo: Concluir plano/ })).toHaveAttribute("href", "/goals");
    expect(listGoals).toHaveBeenCalledWith("me");
    await user.click(screen.getByRole("button", { name: "Fechar notificações" }));
    expect(screen.queryByRole("region", { name: "Notificações" })).not.toBeInTheDocument();
  });

  it("mostra estado vazio quando não há pendências e aciona o tema", async () => {
    vi.mocked(listPendingAssessments).mockResolvedValue([]);
    vi.mocked(listGoals).mockResolvedValue([]);
    const onToggleTheme = vi.fn();
    const user = userEvent.setup();
    render(<Topbar title="Colaboradores" userId="me" userEmail="ana@example.com" theme="light" onToggleTheme={onToggleTheme} />);

    await user.click(screen.getByRole("button", { name: "Ativar modo escuro" }));
    expect(onToggleTheme).toHaveBeenCalledOnce();
    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByText("Nenhuma pendência por enquanto.")).toBeInTheDocument();
  });
});
