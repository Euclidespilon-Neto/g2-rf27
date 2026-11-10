import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { savePdca, type Assessment } from "../api/assessments";
import { MyDevelopmentPlan, TeamDevelopmentPlans } from "./DevelopmentPlans";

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

  it("diz quando o plano ainda não tem ações", () => {
    const onlyObjectives = { ...withPlan, pdca: { ...withPlan.pdca!, development_actions: [] } };
    render(<MyDevelopmentPlan assessments={[onlyObjectives]} myId="dev" onSaved={vi.fn()} />);

    expect(screen.getByRole("region", { name: "Meu plano de desenvolvimento" })).toHaveTextContent("Sem ações ainda.");
  });

  it("não aparece sem plano", () => {
    render(<MyDevelopmentPlan assessments={[{ ...withPlan, pdca: undefined }]} myId="dev" onSaved={vi.fn()} />);

    expect(screen.queryByRole("region", { name: "Meu plano de desenvolvimento" })).not.toBeInTheDocument();
  });
});

describe("TeamDevelopmentPlans", () => {
  const empty: Assessment = { ...withPlan, id: "a2", employee_id: "camila", pdca: undefined };

  it("o gestor monta o plano de quem ainda não tem", async () => {
    const onSaved = vi.fn();
    render(<TeamDevelopmentPlans assessments={[withPlan, empty]} editableIds={new Set(["dev", "camila"])}
      nameOf={(id) => (id === "dev" ? "Pedro Alves" : "Camila Nunes")} onSaved={onSaved} />);

    const section = screen.getByRole("region", { name: "Planos de desenvolvimento da equipe" });
    expect(section).toHaveTextContent("Executar · 1 de 2 ações concluídas");
    expect(section).toHaveTextContent("Sem plano ainda");
    await userEvent.click(within(section).getByRole("button", { name: "Abrir plano de Camila Nunes" }));

    const form = screen.getByRole("form", { name: "Plano de Camila Nunes" });
    await userEvent.selectOptions(within(form).getByLabelText("Etapa do PDCA"), "plan");
    await userEvent.type(within(form).getByLabelText("Objetivo 1"), "Ganhar autonomia");
    await userEvent.click(within(form).getByRole("button", { name: "+ Ação" }));
    await userEvent.type(within(form).getByLabelText("Competência da ação 1"), "Autonomia");
    await userEvent.type(within(form).getByLabelText("Ação 1"), "Liderar uma entrega");
    await userEvent.type(within(form).getByLabelText("Prazo da ação 1"), "2026-12-20");
    await userEvent.click(within(form).getByRole("button", { name: "Salvar plano" }));

    expect(savePdca).toHaveBeenCalledWith("a2", {
      current_stage: "plan",
      objectives: ["Ganhar autonomia"],
      development_actions: [{ competency: "Autonomia", action: "Liderar uma entrega", deadline: "2026-12-20", completed: false }],
    });
    expect(onSaved).toHaveBeenCalledWith("Plano de Camila Nunes salvo.");
  });

  it("não mostra quem não está na equipe", () => {
    render(<TeamDevelopmentPlans assessments={[withPlan]} editableIds={new Set()} nameOf={() => "X"} onSaved={vi.fn()} />);

    expect(screen.queryByRole("region", { name: "Planos de desenvolvimento da equipe" })).not.toBeInTheDocument();
  });
});
