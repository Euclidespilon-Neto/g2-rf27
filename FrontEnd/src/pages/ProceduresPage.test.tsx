import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas, type Area } from "../api/areas";
import { getCurrentUser } from "../api/auth";
import { getOrgChart } from "../api/people";
import { listProcedureCategories } from "../api/procedureCategories";
import { getMyPermissions } from "../api/permissions";
import {
  approveProcedure,
  createProcedure,
  listAwaitingMyReview,
  listProcedures,
  rejectProcedure,
  submitProcedure,
  updateProcedure,
  type Procedure,
} from "../api/procedures";
import { ProceduresPage } from "./ProceduresPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/auth", () => ({ getCurrentUser: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/people", () => ({ getOrgChart: vi.fn() }));
vi.mock("../api/procedureCategories", () => ({ listProcedureCategories: vi.fn() }));
vi.mock("../api/procedures", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../api/procedures")>()),
  approveProcedure: vi.fn(),
  createProcedure: vi.fn(),
  deleteProcedure: vi.fn(),
  listAwaitingMyReview: vi.fn(),
  listProcedures: vi.fn(),
  rejectProcedure: vi.fn(),
  submitProcedure: vi.fn(),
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
  vi.mocked(listAwaitingMyReview).mockResolvedValue([]);
  vi.mocked(listProcedureCategories).mockResolvedValue([
    { id: "c-ti", name: "TI", procedures: 1 }, { id: "c-rh", name: "RH", procedures: 0 },
  ]);
  vi.mocked(getOrgChart).mockResolvedValue([
    { id: "u1", full_name: "Ana Souza", email: "ana@example.com", position: null, area_id: "t1", area_name: "Tecnologia", manager_id: "g1" },
  ]);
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

    expect(screen.getByLabelText("Área")).toHaveValue("Tecnologia");
    const category = screen.getByLabelText("Categoria");
    expect(within(category).getAllByRole("option").map((option) => option.textContent)).toEqual(["Sem categoria", "TI", "RH"]);
    await user.selectOptions(category, "c-rh");
    await user.click(screen.getByRole("button", { name: "Salvar rascunho" }));

    expect(createProcedure).toHaveBeenCalledWith({
      title: "Férias", summary: "", category_id: "c-rh", area_id: "t1", content: "**Pedir** ao gestor",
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
    await user.click(screen.getByRole("button", { name: "Salvar rascunho" }));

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

    await waitFor(() => expect(listProcedures).toHaveBeenLastCalledWith({ q: "", area_id: "t1", category_id: "", status: "draft" }));
    const list = screen.getByRole("list", { name: "Procedimentos" });
    expect(within(list).queryByText("Abertura de chamado")).not.toBeInTheDocument();
    expect(within(list).getByText("Backup noturno")).toBeInTheDocument();
    expect(within(list).getByText("Rascunho")).toBeInTheDocument();
  });

  it("envia para aprovação e mostra quem precisa aprovar", async () => {
    const created = { ...backup, id: "p3", title: "Deploy", status: "draft" as const };
    vi.mocked(createProcedure).mockResolvedValue(created);
    vi.mocked(submitProcedure).mockResolvedValue({ ...created, status: "pending_supervisor", current_reviewer_name: "Carla Gestora" });
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: /Novo procedimento/ }));
    await user.type(screen.getByLabelText("Título"), "Deploy");
    await user.type(screen.getByLabelText("Conteúdo"), "Rodar a pipeline");
    await user.click(screen.getByRole("button", { name: "Enviar para aprovação" }));

    expect(submitProcedure).toHaveBeenCalledWith("p3");
    expect(await screen.findByText('"Deploy" enviado. Aguardando gestor: Carla Gestora.')).toBeInTheDocument();
    const reader = screen.getByRole("article", { name: "Deploy" });
    expect(within(reader).getByText("Aguardando gestor")).toBeInTheDocument();
  });

  it("o aprovador aprova ou devolve com motivo", async () => {
    const pending = { ...backup, status: "pending_supervisor" as const, created_by_id: "outro", current_reviewer_name: "Ana Souza" };
    vi.mocked(listProcedures).mockResolvedValue([pending]);
    vi.mocked(listAwaitingMyReview).mockResolvedValue([pending]);
    vi.mocked(approveProcedure).mockResolvedValue({ ...pending, status: "pending_manager", current_reviewer_name: "Diretor" });
    vi.mocked(rejectProcedure).mockResolvedValue({ ...pending, status: "rejected", rejection_reason: "Falta o rollback" });
    const user = userEvent.setup();
    render(<ProceduresPage />);

    const review = await screen.findByRole("generic", { name: "Sua aprovação" });
    await user.click(within(review).getByRole("button", { name: "Devolver" }));
    const confirm = within(review).getByRole("button", { name: "Confirmar devolução" });
    expect(confirm).toBeDisabled();
    await user.type(within(review).getByLabelText("Motivo da devolução"), "Falta o rollback");
    await user.click(confirm);
    expect(rejectProcedure).toHaveBeenCalledWith("p2", "Falta o rollback");
    expect(await screen.findByText('"Backup noturno" devolvido ao autor.')).toBeInTheDocument();
  });

  it("o aprovador aprova e o procedimento segue para o gerente", async () => {
    const pending = { ...backup, status: "pending_supervisor" as const, created_by_id: "outro" };
    vi.mocked(listProcedures).mockResolvedValue([pending]);
    vi.mocked(listAwaitingMyReview).mockResolvedValue([pending]);
    vi.mocked(approveProcedure).mockResolvedValue({ ...pending, status: "pending_manager", current_reviewer_name: "Diretor" });
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: "Aprovar" }));

    expect(approveProcedure).toHaveBeenCalledWith("p2");
    expect(await screen.findByText('"Backup noturno" aprovado. Agora: Aguardando gerente (Diretor).')).toBeInTheDocument();
  });

  it("devolvido mostra o motivo e o autor envia de novo; quem não é autor não edita", async () => {
    const rejected = {
      ...backup, status: "rejected" as const, rejection_reason: "Falta o rollback",
      reviews: [{ action: "rejected" as const, stage: "pending_supervisor", reviewer_name: "Carla", comment: "Falta o rollback", created_at: "2026-11-09T10:00:00" }],
    };
    vi.mocked(listProcedures).mockResolvedValue([rejected, { ...chamado, created_by_id: "outro" }]);
    vi.mocked(submitProcedure).mockResolvedValue({ ...rejected, status: "pending_supervisor", current_reviewer_name: "Carla" });
    const user = userEvent.setup();
    render(<ProceduresPage />);

    expect((await screen.findByText("Devolvido:")).closest("p")).toHaveTextContent("Devolvido: Falta o rollback");
    expect(screen.getByRole("region", { name: "Histórico de aprovação" })).toHaveTextContent("Devolvido por Carla");
    await user.click(screen.getByRole("button", { name: "Enviar de novo" }));
    expect(submitProcedure).toHaveBeenCalledWith("p2");

    await user.click(screen.getByRole("button", { name: /Abertura de chamado/ }));
    expect(screen.queryByRole("button", { name: "Editar" })).not.toBeInTheDocument();
  });

  it("o RH escolhe qualquer área, inclusive Geral", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["procedures.view", "procedures.create", "procedures.update"]);
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: /Novo procedimento/ }));

    const area = screen.getByLabelText("Área");
    expect(within(area).getByRole("option", { name: "Geral (toda a organização)" })).toBeInTheDocument();
    expect(within(area).getByRole("option", { name: "Tecnologia" })).toBeInTheDocument();
  });

  it("filtra por categoria e só mostra Categorias para quem gerencia", async () => {
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.selectOptions(await screen.findByLabelText("Filtrar por categoria"), "c-ti");
    await waitFor(() => expect(listProcedures).toHaveBeenLastCalledWith(expect.objectContaining({ category_id: "c-ti" })));
    expect(screen.queryByRole("button", { name: "Categorias" })).not.toBeInTheDocument();
  });

  it("o RH abre o gerenciador de categorias", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["procedures.view", "procedure_categories.create"]);
    const user = userEvent.setup();
    render(<ProceduresPage />);

    await user.click(await screen.findByRole("button", { name: "Categorias" }));

    expect(screen.getByRole("region", { name: "Categorias de procedimentos" })).toHaveTextContent("1 procedimento");
  });
});
