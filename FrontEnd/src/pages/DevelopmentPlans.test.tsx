import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { savePdca, type Assessment } from "../api/assessments";
import { MyDevelopmentPlan } from "./DevelopmentPlans";

vi.mock("../api/assessments", () => ({ savePdca: vi.fn() }));

const withPlan: Assessment = {
  id: "a1", employee_id: "dev", status: "completed", score: 70, created_at: "2026-10-01T10:00:00",
  pdca: {
    current_stage: "do",
    objectives: ["Melhorar a comunicação com o time"],
    development_actions: [
      { competency: "Comunicação", action: "Conduzir a daily por um mês", deadline: "2026-12-15", completed: false },
      { competency: "Entrega", action: "Quebrar tarefas em partes menores", deadline: null, completed: true },
    ],
  },
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(savePdca).mockResolvedValue(withPlan);
});

describe("MyDevelopmentPlan", () => {
  it("mostra a etapa, os objetivos e as ações, e marca uma ação como concluída", async () => {
    const onSaved = vi.fn();
    render(<MyDevelopmentPlan assessments={[withPlan]} myId="dev" onSaved={onSaved} />);

    const section = screen.getByRole("region", { name: "Meu plano de desenvolvimento" });
    expect(section).toHaveTextContent("1 de 2 ações concluídas");
    expect(within(section).getByRole("listitem", { current: "step" })).toHaveTextContent("Executar");
    expect(section).toHaveTextContent("Melhorar a comunicação com o time");
    expect(section).toHaveTextContent("Prazo: 15/12/2026");

    await userEvent.click(within(section).getByRole("checkbox", { name: /Conduzir a daily/ }));

    expect(savePdca).toHaveBeenCalledWith("a1", expect.objectContaining({
      current_stage: "do",
      development_actions: [
        expect.objectContaining({ action: "Conduzir a daily por um mês", completed: true }),
        expect.objectContaining({ completed: true }),
      ],
    }));
    expect(onSaved).toHaveBeenCalledWith("Plano de desenvolvimento atualizado.");
  });

  it("não aparece sem plano", () => {
    render(<MyDevelopmentPlan assessments={[{ ...withPlan, pdca: undefined }]} myId="dev" onSaved={vi.fn()} />);

    expect(screen.queryByRole("region", { name: "Meu plano de desenvolvimento" })).not.toBeInTheDocument();
  });
});
