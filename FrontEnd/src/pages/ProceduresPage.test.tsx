import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas, type Area } from "../api/areas";
import { getCurrentUser } from "../api/auth";
import { getMyPermissions } from "../api/permissions";
import {
  createProcedure,
  listProcedures,
  updateProcedure,
  type Procedure,
} from "../api/procedures";
import { ProceduresPage } from "./ProceduresPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/auth", () => ({ getCurrentUser: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/procedures", () => ({
  createProcedure: vi.fn(),
  deleteProcedure: vi.fn(),
  listProcedures: vi.fn(),
  updateProcedure: vi.fn(),
}));

const tech: Area = {
  id: "t1", name: "Tecnologia", description: null, members: [], created_at: "2026-11-04", updated_at: "2026-11-04",
};

const chamado: Procedure = {
  id: "p1", title: "Abertura de chamado", summary: "Como pedir suporte", category: "TI",
  area_id: null, area_name: null, status: "published", version: 2,
  content: "# Passos\n1. **Abrir** o portal\n- [x] Anexar print\n> [!ATENÇÃO] Nunca compartilhe senhas\n<script>alert(1)</script>",
  created_by_id: "u1", updated_by_id: "u1", updated_by_name: "Ana Souza",
  created_at: "2026-11-04T10:00:00", updated_at: "2026-11-05T10:00:00",
};
const backup: Procedure = {
  ...chamado, id: "p2", title: "Backup noturno", category: null, status: "draft", version: 1,
  area_id: "t1", area_name: "Tecnologia", content: "Rodar o script",
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listProcedures).mockResolvedValue([chamado, backup]);
  vi.mocked(listAreas).mockResolvedValue([tech]);
  vi.mocked(getMyPermissions).mockResolvedValue(["procedures.create", "procedures.update"]);
  vi.mocked(getCurrentUser).mockResolvedValue({ message: "ok", user: { user_id: "u1", email: "ana@example.com", role: "employee", sub: "ana@example.com" } });
});

describe("ProceduresPage", () => {
  it("mostra o procedimento selecionado formatado e sem executar HTML", async () => {
    render(<ProceduresPage />);

    const reader = await screen.findByRole("article", { name: "Abertura de chamado" });
    expect(within(reader).getByText("v2")).toBeInTheDocument();
    expect(within(reader).getByText("Geral")).toBeInTheDocument();
    expect(within(reader).getByText(/Ana Souza/)).toBeInTheDocument();
    expect(within(reader).getByRole("heading", { name: "Passos" })).toBeInTheDocument();
    expect(within(reader).getByText("Abrir").tagName).toBe("STRONG");
    expect(within(reader).getByRole("checkbox", { name: "Anexar print" })).toBeChecked();
    expect(within(reader).getByRole("note")).toHaveTextContent("Nunca compartilhe senhas");
    expect(within(reader).getByText("<script>alert(1)</script>")).toBeInTheDocument();
    expect(reader.querySelector("script")).toBeNull();
  });

  it("cria um procedimento com a barra de formatação e pré-visualização ao vivo", async () => {
    const created = { ...chamado, id: "p3", title: "Férias", content: "**Pedir** ao gestor", version: 1 };
    vi.mocked(createProcedure).mockResolvedValue(created);
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: /Novo procedimento/ }));
    await user.type(screen.getByLabelText("Título"), "Férias");
    const editor = screen.getByLabelText("Conteúdo");
    await user.type(editor, "Pedir ao gestor");
    (editor as HTMLTextAreaElement).setSelectionRange(0, 5);
    await user.click(screen.getByRole("button", { name: "Negrito" }));

    expect(editor).toHaveValue("**Pedir** ao gestor");
    const preview = screen.getByRole("region", { name: "Pré-visualização" });
    expect(within(preview).getByText("Pedir").tagName).toBe("STRONG");

    await user.click(screen.getByRole("button", { name: "Salvar" }));

    expect(createProcedure).toHaveBeenCalledWith({
      title: "Férias", summary: "", category: "", area_id: null, status: "published", content: "**Pedir** ao gestor",
    });
    expect(await screen.findByRole("article", { name: "Férias" })).toBeInTheDocument();
  });

  it("insere passos numerados nas linhas selecionadas", async () => {
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: /Novo procedimento/ }));
    const editor = screen.getByLabelText("Conteúdo") as HTMLTextAreaElement;
    await user.type(editor, "Abrir{Enter}Fechar");
    editor.setSelectionRange(0, editor.value.length);
    await user.click(screen.getByRole("button", { name: "Passos numerados" }));

    expect(editor).toHaveValue("1. Abrir\n2. Fechar");
  });

  it("edita o conteúdo e mostra a nova versão", async () => {
    vi.mocked(updateProcedure).mockResolvedValue({ ...chamado, content: "Novo texto", version: 3 });
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: "Editar" }));
    const editor = screen.getByLabelText("Conteúdo");
    await user.clear(editor);
    await user.type(editor, "Novo texto");
    await user.click(screen.getByRole("button", { name: "Salvar" }));

    expect(updateProcedure).toHaveBeenCalledWith("p1", expect.objectContaining({ content: "Novo texto" }));
    const reader = await screen.findByRole("article", { name: "Abertura de chamado" });
    expect(within(reader).getByText("v3")).toBeInTheDocument();
  });

  it("filtra a lista por status e área", async () => {
    const user = userEvent.setup();
    render(<ProceduresPage />);
    await screen.findByRole("article", { name: "Abertura de chamado" });

    vi.mocked(listProcedures).mockResolvedValue([backup]);
    await user.selectOptions(screen.getByLabelText("Filtrar por status"), "draft");
    await user.selectOptions(screen.getByLabelText("Filtrar por área"), "t1");

    await waitFor(() => expect(listProcedures).toHaveBeenLastCalledWith({ q: "", area_id: "t1", status: "draft" }));
    const list = screen.getByRole("list", { name: "Procedimentos" });
    expect(within(list).queryByText("Abertura de chamado")).not.toBeInTheDocument();
    expect(within(list).getByText("Backup noturno")).toBeInTheDocument();
    expect(within(list).getByText("Rascunho")).toBeInTheDocument();
  });
});
