import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listRoutines } from "../api/routines";
import { RoutinesPage } from "./RoutinesPage";

vi.mock("../api/routines", () => ({ listRoutines: vi.fn() }));

const routines = [
  { key: "answer_assessments", name: "Responder avaliações 360°", description: "Responda as avaliações.", href: "/assessments", group: "Minhas rotinas" },
  { key: "track_goals", name: "Acompanhar metas", description: "Veja suas metas.", href: "/goals", group: "Minhas rotinas" },
  { key: "view_nine_box", name: "Consultar o 9-Box", description: "Veja a matriz.", href: "/nine-box", group: "Avaliação de desempenho" },
];

beforeEach(() => vi.resetAllMocks());

describe("RoutinesPage", () => {
  it("mostra só as rotinas devolvidas pela API, agrupadas e com links", async () => {
    vi.mocked(listRoutines).mockResolvedValue({ total: 3, routines });
    render(<RoutinesPage />);

    expect(await screen.findByText("Você tem 3 rotinas liberadas.")).toBeInTheDocument();
    const mine = screen.getByRole("region", { name: "Minhas rotinas" });
    expect(within(mine).getAllByRole("link")).toHaveLength(2);
    expect(within(mine).getByRole("link", { name: /Acompanhar metas/ })).toHaveAttribute("href", "/goals");
    const management = screen.getByRole("region", { name: "Avaliação de desempenho" });
    expect(within(management).getByRole("link", { name: /Consultar o 9-Box/ })).toHaveAttribute("href", "/nine-box");
    expect(screen.queryByText("Cadastrar colaborador")).not.toBeInTheDocument();
  });

  it("informa quando o perfil não tem rotinas", async () => {
    vi.mocked(listRoutines).mockResolvedValue({ total: 0, routines: [] });
    render(<RoutinesPage />);

    expect(await screen.findByText("Nenhuma rotina liberada para o seu perfil.")).toBeInTheDocument();
  });

  it("mostra a falha e carrega de novo ao tentar novamente", async () => {
    vi.mocked(listRoutines)
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce({ total: 1, routines: routines.slice(0, 1) });
    const user = userEvent.setup();
    render(<RoutinesPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar suas rotinas.");
    await user.click(screen.getByRole("button", { name: "Tentar novamente" }));

    expect(await screen.findByText("Você tem 1 rotina liberada.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });
});
