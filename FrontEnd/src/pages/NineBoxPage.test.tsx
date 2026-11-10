import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createPotential, listNineBox, type NineBoxEntry } from "../api/assessments";
import { getCurrentUser } from "../api/auth";
import { getOrgChart } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { NineBoxPage } from "./NineBoxPage";
import { QUADRANTS, bandOf } from "./nineBox";

vi.mock("../api/auth", () => ({ getCurrentUser: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/people", () => ({ getOrgChart: vi.fn() }));
vi.mock("../api/assessments", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../api/assessments")>()),
  createPotential: vi.fn(),
  listNineBox: vi.fn(),
}));

const juliana: NineBoxEntry = {
  employee_id: "e1", okr_score: 98.8, behavioral_score: 91.7, absence_penalty: 0,
  performance_x: 96, potential_y: 91.7, quadrant: "Estrela", missing: [],
};
const thiago: NineBoxEntry = {
  employee_id: "e2", okr_score: 51.4, behavioral_score: 38.4, absence_penalty: 15,
  performance_x: 31.2, potential_y: 50, quadrant: "Questionável", missing: [],
};
const gabriel: NineBoxEntry = {
  employee_id: "e3", okr_score: 60, behavioral_score: null, absence_penalty: 0,
  performance_x: null, potential_y: 75, quadrant: null, missing: ["avaliacao_360"],
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(getCurrentUser).mockResolvedValue({ message: "ok", user: { user_id: "hr", email: "hr@x.com", role: "hr" } } as never);
  vi.mocked(getMyPermissions).mockResolvedValue(["nine_box.view", "potential.create"]);
  vi.mocked(listNineBox).mockResolvedValue([juliana, thiago, gabriel]);
  vi.mocked(getOrgChart).mockResolvedValue([
    { id: "hr", full_name: "Helena Prado" },
    { id: "e1", full_name: "Juliana Rocha" },
    { id: "e2", full_name: "Thiago Ramos" },
    { id: "e3", full_name: "Gabriel Costa" },
    { id: "e9", full_name: "Fora do alcance" },
  ].map((person) => ({ ...person, email: "", position: null, area_id: null, area_name: null, manager_id: null })));
});

describe("NineBoxPage", () => {
  it("explica como a pessoa é avaliada e põe cada uma no quadrante", async () => {
    render(<NineBoxPage />);

    expect(await screen.findByText("Você vê o 9-Box da empresa inteira.")).toBeInTheDocument();
    const star = await screen.findByRole("region", { name: "Estrela" });
    expect(screen.getByText("Como cada pessoa é avaliada")).toBeInTheDocument();
    expect(screen.getByText("60% Metas + 40% Avaliação 360° − faltas")).toBeInTheDocument();
    expect(within(star).getByRole("button", { name: /Juliana Rocha: desempenho 96, potencial 91,7/ })).toBeInTheDocument();
    expect(within(screen.getByRole("region", { name: "Questionável" })).getByText("Thiago Ramos")).toBeInTheDocument();
    expect(screen.getByText("2 pessoas posicionadas · 1 sem posição · clique em alguém para ver a conta")).toBeInTheDocument();
    expect(screen.getByText("Falta: Avaliação 360° concluída")).toBeInTheDocument();
  });

  it("o ? de cada quadrante explica o que ele significa", async () => {
    render(<NineBoxPage />);

    const help = await screen.findByRole("button", { name: "O que significa Enigma?" });
    await userEvent.click(help);

    expect(help).toHaveAttribute("aria-expanded", "true");
    const note = within(screen.getByRole("region", { name: "Enigma" })).getByRole("note");
    expect(note).toHaveTextContent("Mostra potencial, mas ainda não entrega o esperado.");
    await userEvent.click(within(note).getByRole("button", { name: "Entendi" }));
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
  });

  it("mostra a conta de quem foi clicado, com o desconto das faltas", async () => {
    render(<NineBoxPage />);

    await userEvent.click(await screen.findByRole("button", { name: /^Thiago Ramos:/ }));

    const detail = screen.getByRole("complementary", { name: "Como Thiago Ramos foi avaliado" });
    expect(detail).toHaveTextContent("Questionável");
    expect(detail).toHaveTextContent("Metas 51,4 × 60%30,8");
    expect(detail).toHaveTextContent("360° 38,4 × 40%+ 15,4");
    expect(detail).toHaveTextContent("− 15");
    expect(detail).toHaveTextContent("Desempenho31,2 Baixo");
    await userEvent.click(within(detail).getByRole("button", { name: "Fechar detalhe" }));
    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  });

  it("busca apaga quem não bate com o nome", async () => {
    render(<NineBoxPage />);

    await userEvent.type(await screen.findByLabelText("Buscar pessoa"), "juli");

    expect(screen.getByRole("button", { name: /^Thiago Ramos:/ })).toHaveClass("nine-person--dimmed");
    expect(screen.getByRole("button", { name: /^Juliana Rocha:/ })).not.toHaveClass("nine-person--dimmed");
  });

  it("registra o potencial e mostra a faixa resultante", async () => {
    vi.mocked(createPotential).mockResolvedValue(undefined as never);
    render(<NineBoxPage />);

    const select = await screen.findByLabelText("Colaborador");
    expect(within(select).queryByRole("option", { name: "Helena Prado" })).not.toBeInTheDocument();
    expect(within(select).queryByRole("option", { name: "Fora do alcance" })).not.toBeInTheDocument();
    await userEvent.selectOptions(select, "e3");
    const leadership = screen.getByRole("group", { name: "Liderança" });
    await userEvent.click(within(leadership).getByLabelText("5"));
    const ambition = screen.getByRole("group", { name: "Ambição" });
    await userEvent.click(within(ambition).getByLabelText("5"));

    expect(screen.getByText(/Potencial resultante/)).toHaveTextContent("Potencial resultante: 83,3 Alto");
    await userEvent.click(screen.getByRole("button", { name: "Registrar potencial" }));
    expect(createPotential).toHaveBeenCalledWith("e3", { learning_agility: 3, leadership: 5, ambition: 5 });
    expect(await screen.findByText("Potencial de Gabriel Costa registrado.")).toBeInTheDocument();
  });

  it("quem só vê o próprio 9-Box já abre com a própria conta", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["assessments.answer"]);
    vi.mocked(getCurrentUser).mockResolvedValue({ message: "ok", user: { user_id: "e1", email: "j@x.com", role: "employee" } } as never);
    vi.mocked(listNineBox).mockResolvedValue([juliana]);
    render(<NineBoxPage />);

    expect(await screen.findByRole("complementary", { name: "Como Juliana Rocha foi avaliado" })).toBeInTheDocument();
    expect(screen.getByText(/Você vê só a sua posição/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Buscar pessoa")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Fechar detalhe" })).not.toBeInTheDocument();
    expect(screen.queryByText("Registrar potencial")).not.toBeInTheDocument();
  });

  it("supervisor sem permissão vê ele e a equipe, sem o resto da empresa", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["potential.create"]);
    vi.mocked(getCurrentUser).mockResolvedValue({ message: "ok", user: { user_id: "e1", email: "j@x.com", role: "employee" } } as never);
    vi.mocked(listNineBox).mockResolvedValue([juliana, thiago]);
    render(<NineBoxPage />);

    expect(await screen.findByText(/Você vê a sua posição e a de quem está abaixo de você/)).toBeInTheDocument();
    const select = screen.getByLabelText("Colaborador");
    expect(within(select).getAllByRole("option").map((option) => option.textContent))
      .toEqual(["Selecione um colaborador", "Thiago Ramos"]);
  });

  it("destaca em roxo a Estrela com menos de 6 meses de casa", async () => {
    vi.mocked(listNineBox).mockResolvedValue([{ ...juliana, tenure_months: 3, incongruent: true }, thiago]);
    render(<NineBoxPage />);

    const alerts = await screen.findByRole("region", { name: "Alertas de incongruência" });
    expect(alerts).toHaveTextContent("Juliana Rocha");
    expect(alerts).toHaveTextContent("3 meses de casa");
    expect(within(screen.getByRole("region", { name: "Estrela" })).getByText("Rampa")).toBeInTheDocument();

    await userEvent.click(within(alerts).getByRole("button", { name: "Juliana Rocha" }));
    expect(screen.getByRole("complementary", { name: "Como Juliana Rocha foi avaliado" }))
      .toHaveTextContent("Incongruência: Estrela com 3 meses de casa.");
  });

  it("supervisor sem a empresa inteira não vê os alertas", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["potential.create"]);
    vi.mocked(listNineBox).mockResolvedValue([{ ...juliana, tenure_months: 3, incongruent: true }, thiago]);
    render(<NineBoxPage />);

    await screen.findByRole("region", { name: "Estrela" });
    expect(screen.queryByRole("region", { name: "Alertas de incongruência" })).not.toBeInTheDocument();
    expect(screen.queryByText("Rampa")).not.toBeInTheDocument();
  });

  it("tem os nove quadrantes com as faixas certas", () => {
    expect(QUADRANTS.flat()).toHaveLength(9);
    expect(bandOf(49.99)).toBe("low");
    expect(bandOf(50)).toBe("medium");
    expect(bandOf(75)).toBe("high");
  });
});
