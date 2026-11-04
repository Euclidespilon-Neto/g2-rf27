import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  addAreaMember,
  createArea,
  deleteArea,
  listAreas,
  removeAreaMember,
  updateArea,
  type Area,
} from "../api/areas";
import { ApiError } from "../api/client";
import { listEmployees, type Employee } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { AreasPage } from "./AreasPage";

vi.mock("../api/areas", () => ({
  addAreaMember: vi.fn(),
  createArea: vi.fn(),
  deleteArea: vi.fn(),
  listAreas: vi.fn(),
  removeAreaMember: vi.fn(),
  updateArea: vi.fn(),
}));
vi.mock("../api/people", () => ({ listEmployees: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));

const ana = { id: "a1", full_name: "Ana Souza", email: "ana@example.com" };
const tecnologia: Area = {
  id: "t1", name: "Tecnologia", description: null, members: [ana],
  created_at: "2026-11-04", updated_at: "2026-11-04",
};
const financeiro: Area = { ...tecnologia, id: "f1", name: "Financeiro", members: [] };

function employee(id: string, full_name: string, area?: Area): Employee {
  return {
    id, full_name, email: `${id}@example.com`, department: null, position: null,
    is_active: true, created_at: "2026-01-01", area_id: area?.id ?? null, area_name: area?.name ?? null,
  };
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listAreas).mockResolvedValue([financeiro, tecnologia]);
  vi.mocked(getMyPermissions).mockResolvedValue(["areas.create", "areas.update", "areas.delete"]);
  vi.mocked(listEmployees).mockResolvedValue([
    employee("a1", "Ana Souza", tecnologia),
    employee("c1", "Carla Mendes"),
  ]);
});

describe("AreasPage", () => {
  it("lista as áreas e os colaboradores da área escolhida", async () => {
    render(<AreasPage />);

    expect(await screen.findByRole("button", { name: /Financeiro.*0 pessoas/ })).toHaveAttribute("aria-current", "true");
    expect(screen.getByText("Ninguém nesta área ainda.")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /Tecnologia.*1 pessoa/ }));

    expect(screen.getByText("ana@example.com")).toBeInTheDocument();
  });

  it("cria uma área", async () => {
    vi.mocked(createArea).mockResolvedValue({ ...financeiro, id: "r1", name: "RH" });
    render(<AreasPage />);

    await userEvent.type(await screen.findByLabelText("Nome da área"), "  RH ");
    await userEvent.click(screen.getByRole("button", { name: "Criar área" }));

    expect(createArea).toHaveBeenCalledWith({ name: "RH", description: null });
    expect(await screen.findByText('Área "RH" criada.')).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /RH/ })).toHaveAttribute("aria-current", "true");
  });

  it("move a pessoa de área e recarrega as listas", async () => {
    vi.mocked(addAreaMember).mockResolvedValue(financeiro);
    render(<AreasPage />);

    const select = await screen.findByLabelText("Adicionar pessoa");
    expect(screen.getByRole("option", { name: "Ana Souza — hoje em Tecnologia" })).toBeInTheDocument();
    await userEvent.selectOptions(select, "a1");
    await userEvent.click(screen.getByRole("button", { name: "Adicionar" }));

    expect(addAreaMember).toHaveBeenCalledWith("f1", "a1");
    expect(await screen.findByText("Ana Souza agora faz parte de Financeiro. Saiu de Tecnologia.")).toBeInTheDocument();
    expect(listAreas).toHaveBeenCalledTimes(2);
  });

  it("remove colaborador, renomeia e mostra o erro ao excluir área ocupada", async () => {
    vi.mocked(removeAreaMember).mockResolvedValue({ ...tecnologia, members: [] });
    vi.mocked(updateArea).mockResolvedValue({ ...tecnologia, name: "TI" });
    vi.mocked(deleteArea).mockRejectedValue(new ApiError("Esta área tem colaboradores.", 409));
    vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<AreasPage />);

    await userEvent.click(await screen.findByRole("button", { name: /Tecnologia/ }));
    await userEvent.click(screen.getByRole("button", { name: "Remover Ana Souza da área" }));
    expect(removeAreaMember).toHaveBeenCalledWith("t1", "a1");

    const name = screen.getByLabelText("Nome");
    await userEvent.clear(name);
    await userEvent.type(name, "TI");
    await userEvent.click(screen.getByRole("button", { name: "Salvar dados" }));
    expect(updateArea).toHaveBeenCalledWith("t1", { name: "TI", description: null });

    await userEvent.click(screen.getByRole("button", { name: "Excluir área" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Esta área tem colaboradores.");
  });

  it("sem permissão, só consulta", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue([]);
    render(<AreasPage />);

    expect(await screen.findByRole("button", { name: /Financeiro/ })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Criar área" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Adicionar pessoa")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Excluir área" })).not.toBeInTheDocument();
    await waitFor(() => expect(listEmployees).not.toHaveBeenCalled());
  });
});
