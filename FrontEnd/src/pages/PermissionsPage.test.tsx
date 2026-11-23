import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import { listEmployees } from "../api/people";
import {
  addGroupMember,
  createGroup,
  deleteGroup,
  getMyPermissions,
  listGroups,
  listPermissionCatalog,
  removeGroupMember,
  setGroupPermissions,
  updateGroup,
  type PermissionGroup,
} from "../api/permissions";
import { PermissionsPage } from "./PermissionsPage";

vi.mock("../api/people", () => ({ listEmployees: vi.fn() }));
vi.mock("../api/permissions", () => ({
  addGroupMember: vi.fn(),
  createGroup: vi.fn(),
  deleteGroup: vi.fn(),
  getMyPermissions: vi.fn(),
  listGroups: vi.fn(),
  listPermissionCatalog: vi.fn(),
  removeGroupMember: vi.fn(),
  setGroupPermissions: vi.fn(),
  updateGroup: vi.fn(),
}));

const carla = { id: "c1", full_name: "Carla Mendes", email: "carla@example.com" };
const gestores: PermissionGroup = {
  id: "g1", name: "Gestores", description: null, permissions: ["nine_box.view"], members: [],
  created_at: "2026-11-03", updated_at: "2026-11-03",
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listGroups).mockResolvedValue([gestores]);
  vi.mocked(listPermissionCatalog).mockResolvedValue([
    { key: "goals", name: "Metas e OKRs", actions: [
      { key: "goals.view", action: "view", description: "Ver as metas de todos" },
      { key: "goals.create", action: "create", description: "Cadastrar metas" },
      { key: "goals.delete", action: "delete", description: "Excluir metas" },
    ] },
    { key: "nine_box", name: "9-Box", actions: [
      { key: "nine_box.view", action: "view", description: "Consultar a matriz 9-Box" },
    ] },
  ]);
  vi.mocked(getMyPermissions).mockResolvedValue([
    "permissions.view", "permissions.create", "permissions.update", "permissions.delete",
  ]);
  vi.mocked(listEmployees).mockResolvedValue([
    { ...carla, department: null, position: null, is_active: true, created_at: "2026-01-01" },
    { id: "x1", full_name: "Inativo", email: "x@example.com", department: null, position: null, is_active: false, created_at: "2026-01-01" },
  ]);
});

describe("PermissionsPage", () => {
  it("mostra as permissões do grupo em tabela por rotina e ação", async () => {
    render(<PermissionsPage />);

    expect(await screen.findByRole("button", { name: /Gestores.*1 permissão · 0 pessoas/ })).toHaveAttribute("aria-current", "true");
    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("columnheader").map((cell) => cell.textContent))
      .toEqual(["Rotina", "Ver", "Exportar", "Cadastrar", "Alterar", "Excluir", "Responder"]);
    const goalsRow = within(table).getByRole("row", { name: /Metas e OKRs/ });
    expect(within(goalsRow).getAllByRole("checkbox")).toHaveLength(3);
    expect(within(goalsRow).getAllByTitle("Não se aplica")).toHaveLength(3);
    expect(screen.getByLabelText("9-Box: Ver")).toBeChecked();
    expect(screen.getByLabelText("Metas e OKRs: Cadastrar")).not.toBeChecked();
    expect(screen.getByRole("button", { name: "Salvar permissões" })).toBeDisabled();
  });

  it("deixa só leitura para quem pode apenas ver as permissões", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["permissions.view"]);
    render(<PermissionsPage />);

    expect(await screen.findByLabelText("9-Box: Ver")).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Salvar permissões" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Criar grupo" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Excluir grupo" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Adicionar pessoa")).not.toBeInTheDocument();
  });

  it("cria um grupo e passa a editá-lo", async () => {
    const novo = { ...gestores, id: "g2", name: "Avaliadores", permissions: [] };
    vi.mocked(createGroup).mockResolvedValue(novo);
    const user = userEvent.setup();
    render(<PermissionsPage />);

    await user.type(await screen.findByLabelText("Nome do grupo"), "  Avaliadores ");
    await user.click(screen.getByRole("button", { name: "Criar grupo" }));

    expect(createGroup).toHaveBeenCalledWith({
      name: "Avaliadores", description: null, permissions: ["assessments.answer"],
    });
    expect(await screen.findByRole("status")).toHaveTextContent('Grupo "Avaliadores" criado.');
    expect(screen.getByRole("region", { name: "Grupo Avaliadores" })).toBeInTheDocument();
  });

  it("salva permissões marcadas e desmarcadas", async () => {
    vi.mocked(setGroupPermissions).mockResolvedValue({ ...gestores, permissions: ["goals.create", "goals.delete"] });
    const user = userEvent.setup();
    render(<PermissionsPage />);

    await user.click(await screen.findByLabelText("Metas e OKRs: Cadastrar"));
    await user.click(screen.getByLabelText("Metas e OKRs: Excluir"));
    await user.click(screen.getByLabelText("9-Box: Ver"));
    await user.click(screen.getByRole("button", { name: "Salvar permissões" }));

    expect(setGroupPermissions).toHaveBeenCalledWith("g1", ["goals.create", "goals.delete"]);
    expect(await screen.findByText("Permissões salvas.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Gestores.*2 permissões/ })).toBeInTheDocument();
  });

  it("adiciona e remove pessoas só entre colaboradores ativos", async () => {
    vi.mocked(addGroupMember).mockResolvedValue({ ...gestores, members: [carla] });
    vi.mocked(removeGroupMember).mockResolvedValue(gestores);
    const user = userEvent.setup();
    render(<PermissionsPage />);

    const select = await screen.findByLabelText("Adicionar pessoa");
    expect(within(select).queryByText(/Inativo/)).not.toBeInTheDocument();
    await user.selectOptions(select, "c1");
    await user.click(screen.getByRole("button", { name: "Adicionar" }));

    expect(addGroupMember).toHaveBeenCalledWith("g1", "c1");
    expect(await screen.findByText("carla@example.com")).toBeInTheDocument();
    expect(within(screen.getByLabelText("Adicionar pessoa")).queryByText(/Carla/)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Remover Carla Mendes do grupo" }));
    expect(removeGroupMember).toHaveBeenCalledWith("g1", "c1");
    expect(await screen.findByText("Carla Mendes saiu do grupo.")).toBeInTheDocument();
  });

  it("renomeia e exclui o grupo após confirmação", async () => {
    vi.mocked(updateGroup).mockResolvedValue({ ...gestores, name: "Líderes" });
    vi.mocked(deleteGroup).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<PermissionsPage />);

    const name = await screen.findByLabelText("Nome");
    await user.clear(name);
    await user.type(name, "Líderes");
    await user.click(screen.getByRole("button", { name: "Salvar dados" }));
    expect(updateGroup).toHaveBeenCalledWith("g1", { name: "Líderes", description: null });
    expect(await screen.findByRole("button", { name: /Líderes/ })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Excluir grupo" }));
    expect(deleteGroup).toHaveBeenCalledWith("g1");
    expect(await screen.findByText("Nenhum grupo criado ainda.")).toBeInTheDocument();
  });

  it("mostra o erro da API sem perder o grupo", async () => {
    vi.mocked(setGroupPermissions).mockRejectedValue(new ApiError("Falha ao salvar.", 500));
    const user = userEvent.setup();
    render(<PermissionsPage />);

    await user.click(await screen.findByLabelText("Metas e OKRs: Cadastrar"));
    await user.click(screen.getByRole("button", { name: "Salvar permissões" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Falha ao salvar.");
    expect(screen.getByLabelText("Metas e OKRs: Cadastrar")).toBeChecked();
  });

  it("avisa quem não pode gerenciar permissões", async () => {
    vi.mocked(listGroups).mockRejectedValue(new ApiError("Permissão necessária.", 403));
    render(<PermissionsPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Você não tem permissão para gerenciar grupos e permissões.");
    expect(screen.queryByRole("button", { name: "Criar grupo" })).not.toBeInTheDocument();
  });
});
