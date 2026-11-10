import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { getCurrentUser } from "../api/auth";
import { ApiError } from "../api/client";
import {
  acceptGoal,
  approveProgress,
  deleteGoal,
  getGoalHistory,
  listGoals,
  listReviewableRequests,
  rejectProgress,
  requestProgress,
  updateGoal,
  type Goal,
  type ProgressRequest,
} from "../api/goals";
import { getOrgChart } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { GoalsPage } from "./GoalsPage";

vi.mock("../api/auth", () => ({ getCurrentUser: vi.fn() }));
vi.mock("../api/people", () => ({ getOrgChart: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/goals", () => ({
  acceptGoal: vi.fn(),
  approveProgress: vi.fn(),
  createGoal: vi.fn(),
  deleteGoal: vi.fn(),
  updateGoal: vi.fn(),
  getGoalHistory: vi.fn(),
  listGoals: vi.fn(),
  listReviewableRequests: vi.fn(),
  rejectProgress: vi.fn(),
  requestProgress: vi.fn(),
}));

const request: ProgressRequest = {
  id: "r1", goal_id: "g1", goal_title: "Entregas do trimestre", employee_id: "dev", employee_name: "Pedro Alves",
  previous_value: 4, requested_value: 6, target_value: 10, unit: "entregas", note: "Subi duas entregas",
  status: "pending", reviewer_name: null, review_comment: null, created_at: "2026-11-05T10:00:00", reviewed_at: null,
};
const goal: Goal = {
  id: "g1", employee_id: "dev", title: "Entregas do trimestre", description: null, target_value: 10,
  current_value: 4, unit: "entregas", start_date: null, due_date: null, status: "active",
  created_at: "2026-10-01T10:00:00", accepted_at: "2026-10-02T10:00:00", latest_request: null,
};

function loginAs(userId: string, permissions: string[] = []) {
  vi.mocked(getCurrentUser).mockResolvedValue({ message: "ok", user: { user_id: userId, email: `${userId}@x.com` } } as never);
  vi.mocked(getMyPermissions).mockResolvedValue(permissions);
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listGoals).mockResolvedValue([goal]);
  vi.mocked(listReviewableRequests).mockResolvedValue([]);
  vi.mocked(getOrgChart).mockResolvedValue([
    { id: "dev", full_name: "Pedro Alves", email: "dev@x.com", position: null, area_id: null, area_name: null, manager_id: "lead" },
    { id: "lead", full_name: "Juliana Rocha", email: "lead@x.com", position: null, area_id: null, area_name: null, manager_id: null },
  ]);
  loginAs("dev");
});

describe("GoalsPage: progresso com aprovação", () => {
  it("o dono informa o progresso, e a meta fica aguardando o gestor", async () => {
    vi.mocked(requestProgress).mockResolvedValue(request);
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Informar progresso" }));
    const form = screen.getByRole("form", { name: "Informar progresso de Entregas do trimestre" });
    const value = within(form).getByLabelText("Novo valor (entregas)");
    await userEvent.clear(value);
    await userEvent.type(value, "6");
    await userEvent.type(within(form).getByLabelText("Observação para o gestor"), "Subi duas entregas");
    vi.mocked(listGoals).mockResolvedValue([{ ...goal, latest_request: request }]);
    await userEvent.click(within(form).getByRole("button", { name: "Enviar para aprovação" }));

    expect(requestProgress).toHaveBeenCalledWith("g1", 6, "Subi duas entregas");
    expect(await screen.findByText("Progresso enviado para a aprovação do gestor.")).toBeInTheDocument();
    expect(await screen.findByText(/Aguardando aprovação do gestor: 6 entregas/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Informar progresso" })).not.toBeInTheDocument();
  });

  it("quem não é dono não informa progresso, e o recusado mostra o motivo", async () => {
    loginAs("lead");
    vi.mocked(listGoals).mockResolvedValue([{
      ...goal, latest_request: { ...request, status: "rejected", reviewer_name: "Juliana Rocha", review_comment: "Faltou a evidência" },
    }]);
    render(<GoalsPage />);

    expect(await screen.findByText("Último progresso recusado por Juliana Rocha: Faltou a evidência")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Informar progresso" })).not.toBeInTheDocument();
  });

  it("mostra o histórico da meta", async () => {
    vi.mocked(getGoalHistory).mockResolvedValue([
      { ...request, status: "approved", reviewer_name: "Juliana Rocha", reviewed_at: "2026-11-05T12:00:00" },
    ]);
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Ver histórico" }));

    const history = await screen.findByRole("list", { name: "Histórico de Entregas do trimestre" });
    expect(history).toHaveTextContent("Aprovado");
    expect(history).toHaveTextContent("4 entregas → 6 entregas");
    expect(history).toHaveTextContent("aprovado por Juliana Rocha");
    expect(history).toHaveTextContent("“Subi duas entregas”");
  });

  it("o gestor aprova o progresso da equipe", async () => {
    loginAs("lead");
    vi.mocked(listReviewableRequests).mockResolvedValueOnce([request]).mockResolvedValue([]);
    vi.mocked(approveProgress).mockResolvedValue({ ...request, status: "approved" });
    render(<GoalsPage />);

    const panel = await screen.findByRole("region", { name: "Aprovações pendentes" });
    const item = within(panel).getByRole("listitem", { name: "Progresso de Pedro Alves em Entregas do trimestre" });
    expect(item).toHaveTextContent("4 entregas → 6 entregas de 10 entregas (60%)");
    await userEvent.click(within(item).getByRole("button", { name: "Aprovar" }));

    expect(approveProgress).toHaveBeenCalledWith("r1");
    expect(await screen.findByText("Progresso de Pedro Alves aprovado.")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Aprovações pendentes" })).not.toBeInTheDocument();
  });

  it("recusar exige motivo e mostra o erro da API", async () => {
    loginAs("lead");
    vi.mocked(listReviewableRequests).mockResolvedValue([request]);
    vi.mocked(rejectProgress).mockRejectedValue(new ApiError("Este pedido já foi revisado.", 409));
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Recusar" }));
    const confirm = screen.getByRole("button", { name: "Confirmar recusa" });
    expect(confirm).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Motivo da recusa"), "Sem evidência");
    await userEvent.click(confirm);

    expect(rejectProgress).toHaveBeenCalledWith("r1", "Sem evidência");
    expect(await screen.findByRole("alert")).toHaveTextContent("Este pedido já foi revisado.");
  });
});

describe("GoalsPage: editar e excluir", () => {
  it("sem permissão não aparecem Editar nem Excluir", async () => {
    render(<GoalsPage />);

    await screen.findByText("Entregas do trimestre");
    expect(screen.queryByRole("button", { name: "Editar" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Excluir" })).not.toBeInTheDocument();
  });

  it("edita a meta e pode cancelá-la", async () => {
    loginAs("hr", ["goals.update"]);
    vi.mocked(updateGoal).mockResolvedValue(goal);
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Editar" }));
    const form = screen.getByRole("form", { name: "Editar Entregas do trimestre" });
    const target = within(form).getByLabelText("Valor-alvo");
    await userEvent.clear(target);
    await userEvent.type(target, "12");
    await userEvent.click(within(form).getByLabelText(/Meta cancelada/));
    await userEvent.click(within(form).getByRole("button", { name: "Salvar meta" }));

    expect(updateGoal).toHaveBeenCalledWith("g1", {
      title: "Entregas do trimestre", description: null, target_value: 12, unit: "entregas",
      start_date: null, due_date: null, status: "cancelled",
    });
    expect(await screen.findByText('Meta "Entregas do trimestre" atualizada.')).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Excluir" })).not.toBeInTheDocument();
  });

  it("recusa prazo antes da data inicial sem chamar a API", async () => {
    loginAs("hr", ["goals.update"]);
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Editar" }));
    const form = screen.getByRole("form", { name: "Editar Entregas do trimestre" });
    await userEvent.type(within(form).getByLabelText("Data inicial"), "2026-11-10");
    await userEvent.type(within(form).getByLabelText("Prazo final"), "2026-11-01");
    await userEvent.click(within(form).getByRole("button", { name: "Salvar meta" }));

    expect(screen.getByRole("alert")).toHaveTextContent("O prazo final não pode ser anterior à data inicial.");
    expect(updateGoal).not.toHaveBeenCalled();
  });

  it("exclui a meta depois de confirmar", async () => {
    loginAs("hr", ["goals.delete"]);
    vi.mocked(deleteGoal).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<GoalsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Excluir" }));

    expect(deleteGoal).toHaveBeenCalledWith("g1");
    expect(await screen.findByText('Meta "Entregas do trimestre" excluída.')).toBeInTheDocument();
  });
});

describe("GoalsPage: aceite digital", () => {
  it("o dono aceita a meta e só depois pode informar progresso", async () => {
    vi.mocked(listGoals).mockResolvedValue([{ ...goal, accepted_at: null }]);
    vi.mocked(acceptGoal).mockResolvedValue(goal);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<GoalsPage />);

    expect(await screen.findByText(/Aguardando seu aceite/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Informar progresso" })).not.toBeInTheDocument();
    vi.mocked(listGoals).mockResolvedValue([goal]);
    await userEvent.click(screen.getByRole("button", { name: "Aceitar meta" }));

    expect(window.confirm).toHaveBeenCalledWith(expect.stringContaining("Alvo: 10 entregas"));
    expect(acceptGoal).toHaveBeenCalledWith("g1");
    expect(await screen.findByText('Meta "Entregas do trimestre" aceita.')).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Informar progresso" })).toBeInTheDocument();
    expect(screen.getByText(/Meta aceita em/)).toBeInTheDocument();
  });

  it("o gestor vê que a meta aguarda o aceite do colaborador", async () => {
    loginAs("lead");
    vi.mocked(listGoals).mockResolvedValue([{ ...goal, accepted_at: null }]);
    render(<GoalsPage />);

    expect(await screen.findByText(/Aguardando aceite do colaborador/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Aceitar meta" })).not.toBeInTheDocument();
  });
});
