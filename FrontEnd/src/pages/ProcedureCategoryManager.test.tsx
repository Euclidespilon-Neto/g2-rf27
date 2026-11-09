import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import {
  createProcedureCategory,
  deleteProcedureCategory,
  renameProcedureCategory,
} from "../api/procedureCategories";
import { ProcedureCategoryManager } from "./ProcedureCategoryManager";

vi.mock("../api/procedureCategories", () => ({
  createProcedureCategory: vi.fn(),
  deleteProcedureCategory: vi.fn(),
  renameProcedureCategory: vi.fn(),
}));

const categories = [{ id: "c-ti", name: "TI", procedures: 2 }, { id: "c-rh", name: "RH", procedures: 0 }];
const all = { create: true, update: true, delete: true };

beforeEach(() => vi.resetAllMocks());

describe("ProcedureCategoryManager", () => {
  it("cria, renomeia e exclui categorias", async () => {
    const onChanged = vi.fn();
    vi.mocked(createProcedureCategory).mockResolvedValue({ id: "c-new", name: "Segurança", procedures: 0 });
    vi.mocked(renameProcedureCategory).mockResolvedValue({ id: "c-ti", name: "Tecnologia", procedures: 2 });
    vi.mocked(deleteProcedureCategory).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<ProcedureCategoryManager categories={categories} can={all} onChanged={onChanged} onClose={vi.fn()} />);

    await user.type(screen.getByLabelText("Nova categoria"), "  Segurança ");
    await user.click(screen.getByRole("button", { name: "Adicionar" }));
    expect(createProcedureCategory).toHaveBeenCalledWith("Segurança");
    expect(onChanged).toHaveBeenCalledWith('Categoria "Segurança" criada.');

    await user.click(screen.getByRole("button", { name: "Renomear TI" }));
    const name = screen.getByLabelText("Novo nome de TI");
    await user.clear(name);
    await user.type(name, "Tecnologia");
    await user.click(screen.getByRole("button", { name: "Salvar" }));
    expect(renameProcedureCategory).toHaveBeenCalledWith("c-ti", "Tecnologia");

    await user.click(screen.getByRole("button", { name: "Excluir RH" }));
    expect(deleteProcedureCategory).toHaveBeenCalledWith("c-rh");
  });

  it("mostra o erro quando a categoria está em uso", async () => {
    vi.mocked(deleteProcedureCategory).mockRejectedValue(new ApiError("Esta categoria tem procedimentos.", 409));
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<ProcedureCategoryManager categories={categories} can={all} onChanged={vi.fn()} onClose={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Excluir TI" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Esta categoria tem procedimentos.");
  });

  it("sem permissão de cadastrar, não mostra o formulário", () => {
    render(<ProcedureCategoryManager categories={categories} can={{ create: false, update: true, delete: false }}
      onChanged={vi.fn()} onClose={vi.fn()} />);

    expect(screen.queryByLabelText("Nova categoria")).not.toBeInTheDocument();
    const list = screen.getByRole("list");
    expect(within(list).getByRole("button", { name: "Renomear TI" })).toBeInTheDocument();
    expect(within(list).queryByRole("button", { name: "Excluir TI" })).not.toBeInTheDocument();
  });
});
