import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import {
  createDocumentCategory,
  deleteDocumentCategory,
  renameDocumentCategory,
} from "../api/documentCategories";
import { DocumentCategoryManager } from "./DocumentCategoryManager";

vi.mock("../api/documentCategories", () => ({
  createDocumentCategory: vi.fn(),
  deleteDocumentCategory: vi.fn(),
  renameDocumentCategory: vi.fn(),
}));

const categories = [{ id: "c-ti", name: "TI", documents: 2 }, { id: "c-rh", name: "RH", documents: 0 }];
const all = { create: true, update: true, delete: true };

beforeEach(() => vi.resetAllMocks());

describe("DocumentCategoryManager", () => {
  it("cria, renomeia e exclui categorias", async () => {
    const onChanged = vi.fn();
    vi.mocked(createDocumentCategory).mockResolvedValue({ id: "c-new", name: "Segurança", documents: 0 });
    vi.mocked(renameDocumentCategory).mockResolvedValue({ id: "c-ti", name: "Tecnologia", documents: 2 });
    vi.mocked(deleteDocumentCategory).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<DocumentCategoryManager categories={categories} can={all} onChanged={onChanged} onClose={vi.fn()} />);

    await user.type(screen.getByLabelText("Nova categoria"), "  Segurança ");
    await user.click(screen.getByRole("button", { name: "Adicionar" }));
    expect(createDocumentCategory).toHaveBeenCalledWith("Segurança");
    expect(onChanged).toHaveBeenCalledWith('Categoria "Segurança" criada.');

    await user.click(screen.getByRole("button", { name: "Renomear TI" }));
    const name = screen.getByLabelText("Novo nome de TI");
    await user.clear(name);
    await user.type(name, "Tecnologia");
    await user.click(screen.getByRole("button", { name: "Salvar" }));
    expect(renameDocumentCategory).toHaveBeenCalledWith("c-ti", "Tecnologia");

    await user.click(screen.getByRole("button", { name: "Excluir RH" }));
    expect(deleteDocumentCategory).toHaveBeenCalledWith("c-rh");
  });

  it("mostra o erro quando a categoria está em uso", async () => {
    vi.mocked(deleteDocumentCategory).mockRejectedValue(new ApiError("Esta categoria tem documentos.", 409));
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<DocumentCategoryManager categories={categories} can={all} onChanged={vi.fn()} onClose={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Excluir TI" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Esta categoria tem documentos.");
  });

  it("sem permissão de cadastrar, não mostra o formulário", () => {
    render(<DocumentCategoryManager categories={categories} can={{ create: false, update: true, delete: false }}
      onChanged={vi.fn()} onClose={vi.fn()} />);

    expect(screen.queryByLabelText("Nova categoria")).not.toBeInTheDocument();
    const list = screen.getByRole("list");
    expect(within(list).getByRole("button", { name: "Renomear TI" })).toBeInTheDocument();
    expect(within(list).queryByRole("button", { name: "Excluir TI" })).not.toBeInTheDocument();
  });
});
