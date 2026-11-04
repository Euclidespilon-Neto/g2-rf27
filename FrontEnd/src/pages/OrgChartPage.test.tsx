import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas } from "../api/areas";
import { ApiError } from "../api/client";
import { getOrgChart, updateOrganization, type OrgNode } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { OrgChartPage } from "./OrgChartPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/people", () => ({ getOrgChart: vi.fn(), updateOrganization: vi.fn() }));

const node = (id: string, full_name: string, manager_id: string | null, area_id: string | null = "tec"): OrgNode => ({
  id, full_name, email: `${id}@example.com`, position: "Analista", area_id,
  area_name: area_id === "tec" ? "Tecnologia" : area_id === "rh" ? "Pessoas" : null, manager_id,
});

const people = [
  node("ceo", "Clara Diretora", null, "rh"),
  node("ges", "Gustavo Gestor", "ceo"),
  node("dev", "Davi Dev", "ges"),
  node("ana", "Ana Analista", "ges"),
  node("sem", "Sérgio Sem Chefe", null, null),
];

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(getOrgChart).mockResolvedValue(people);
  vi.mocked(listAreas).mockResolvedValue([
    { id: "rh", name: "Pessoas", description: null, members: [], created_at: "", updated_at: "" },
    { id: "tec", name: "Tecnologia", description: null, members: [], created_at: "", updated_at: "" },
  ]);
  vi.mocked(getMyPermissions).mockResolvedValue(["employees.update"]);
});

function branchOf(name: string) {
  return screen.getByRole("button", { name: `Editar ${name}` }).closest("li") as HTMLElement;
}

describe("OrgChartPage", () => {
  it("desenha a árvore pelo supervisor", async () => {
    render(<OrgChartPage />);

    await screen.findByRole("button", { name: "Editar Clara Diretora" });
    const tree = screen.getByRole("region", { name: "Árvore do organograma" });
    const roots = within(tree).getAllByRole("list")[0].children;
    expect([...roots].map((li) => li.querySelector("strong")?.textContent)).toEqual(["Clara Diretora", "Sérgio Sem Chefe"]);
    expect(within(branchOf("Gustavo Gestor")).getByRole("button", { name: "Editar Ana Analista" })).toBeInTheDocument();
    expect(within(branchOf("Clara Diretora")).getByRole("button", { name: /equipe de Clara Diretora/ })).toHaveTextContent("3 pessoas");
    expect(screen.getByText("5 pessoas · 2 no topo · 1 sem área")).toBeInTheDocument();
  });

  it("recolhe e mostra a equipe", async () => {
    render(<OrgChartPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Recolher a equipe de Gustavo Gestor" }));
    expect(screen.queryByRole("button", { name: "Editar Davi Dev" })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Mostrar a equipe de Gustavo Gestor" }));
    expect(screen.getByRole("button", { name: "Editar Davi Dev" })).toBeInTheDocument();
  });

  it("muda supervisor e área, sem oferecer quem está abaixo", async () => {
    vi.mocked(updateOrganization).mockResolvedValue({ ...people[1], manager_id: null, area_id: "rh", area_name: "Pessoas" });
    render(<OrgChartPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Editar Gustavo Gestor" }));
    const form = screen.getByRole("form", { name: "Organização de Gustavo Gestor" });
    const supervisor = within(form).getByLabelText("Supervisor direto");
    expect(within(supervisor).getAllByRole("option").map((option) => option.textContent))
      .toEqual(["Sem supervisor (topo da árvore)", "Clara Diretora", "Sérgio Sem Chefe"]);

    await userEvent.selectOptions(supervisor, "");
    await userEvent.selectOptions(within(form).getByLabelText("Área"), "rh");
    await userEvent.click(within(form).getByRole("button", { name: "Salvar" }));

    expect(updateOrganization).toHaveBeenCalledWith("ges", { area_id: "rh", manager_id: null });
    expect(await screen.findByText("Organização de Gustavo Gestor atualizada.")).toBeInTheDocument();
    expect(screen.getByText("5 pessoas · 3 no topo · 1 sem área")).toBeInTheDocument();
  });

  it("mostra o erro da API ao salvar", async () => {
    vi.mocked(updateOrganization).mockRejectedValue(new ApiError("Davi Dev está abaixo deste colaborador no organograma.", 422));
    render(<OrgChartPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Editar Sérgio Sem Chefe" }));
    await userEvent.selectOptions(screen.getByLabelText("Supervisor direto"), "dev");
    await userEvent.click(screen.getByRole("button", { name: "Salvar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Davi Dev está abaixo");
  });

  it("sem permissão, só consulta", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue([]);
    render(<OrgChartPage />);

    expect(await screen.findByText("Clara Diretora")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Editar/ })).not.toBeInTheDocument();
    expect(screen.queryByText(/Clique em alguém/)).not.toBeInTheDocument();
  });
});
