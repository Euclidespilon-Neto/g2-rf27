import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas, type Area } from "../api/areas";
import { getCurrentUser } from "../api/auth";
import { ApiError } from "../api/client";
import { listDocumentCategories } from "../api/documentCategories";
import {
  approveDocument,
  deleteDocument,
  downloadDocument,
  getDocument,
  listAwaitingMyReview,
  listDocuments,
  readDocument,
  rejectDocument,
  replaceDocumentFile,
  searchDocuments,
  uploadDocument,
  type DocumentItem,
} from "../api/documents";
import { getMyPermissions } from "../api/permissions";
import { DocumentsPage } from "./DocumentsPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/auth", () => ({ getCurrentUser: vi.fn() }));
vi.mock("../api/documentCategories", () => ({ listDocumentCategories: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/documents", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../api/documents")>()),
  approveDocument: vi.fn(),
  deleteDocument: vi.fn(),
  downloadDocument: vi.fn(),
  getDocument: vi.fn(),
  listAwaitingMyReview: vi.fn(),
  listDocuments: vi.fn(),
  readDocument: vi.fn(),
  rejectDocument: vi.fn(),
  replaceDocumentFile: vi.fn(),
  searchDocuments: vi.fn(),
  uploadDocument: vi.fn(),
}));

const area = (id: string, name: string): Area => ({
  id, name, description: null, members: [], created_at: "2026-11-04", updated_at: "2026-11-04",
});
const pessoas = area("p1", "Pessoas e Cultura");
const financeiro = area("f1", "Financeiro");

const manual: DocumentItem = {
  id: "d1", name: "Manual de férias", area_id: "p1", area_name: "Pessoas e Cultura",
  file_name: "ferias.docx", content_type: "application/octet-stream", size_bytes: 40659,
  chunk_count: 5, uploaded_by_id: "hr-1", status: "published", created_at: "2026-11-04T10:00:00",
};
const reembolso: DocumentItem = {
  ...manual, id: "d2", name: "Reembolso", area_id: "f1", area_name: "Financeiro", file_name: "reembolso.txt", size_bytes: 800,
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listDocuments).mockResolvedValue([manual, reembolso]);
  vi.mocked(listAwaitingMyReview).mockResolvedValue([]);
  vi.mocked(listDocumentCategories).mockResolvedValue([]);
  vi.mocked(listAreas).mockResolvedValue([financeiro, pessoas]);
  vi.mocked(getMyPermissions).mockResolvedValue(["documents.view", "documents.create", "documents.delete"]);
  vi.mocked(getCurrentUser).mockResolvedValue({ message: "", user: { user_id: "hr-1", email: "", role: "hr", sub: "" } });
});

function loginAsPedro() {
  vi.mocked(getMyPermissions).mockResolvedValue(["assessments.answer"]);
  vi.mocked(getCurrentUser).mockResolvedValue({ message: "", user: { user_id: "pedro", email: "", role: "employee", sub: "" } });
  vi.mocked(listAreas).mockResolvedValue([
    financeiro, { ...pessoas, members: [{ id: "pedro", full_name: "Pedro", email: "pedro@x.com" }] },
  ]);
}

describe("DocumentsPage", () => {
  it("lista os documentos e filtra por área", async () => {
    render(<DocumentsPage />);

    const table = await screen.findByRole("table");
    const row = within(table).getByRole("row", { name: /Manual de férias/ });
    expect(row).toHaveTextContent("Pessoas e Cultura");
    expect(row).toHaveTextContent("40 KB");
    expect(row).toHaveTextContent("5");

    await userEvent.selectOptions(screen.getByLabelText("Filtrar por área"), "f1");

    expect(within(table).queryByRole("row", { name: /Manual de férias/ })).not.toBeInTheDocument();
    expect(within(table).getByRole("row", { name: /Reembolso/ })).toBeInTheDocument();
  });

  it("envia nome, área e arquivo e mostra quantos trechos foram gerados", async () => {
    vi.mocked(uploadDocument).mockResolvedValue({ ...manual, id: "d3", name: "Código de conduta", chunk_count: 3 });
    render(<DocumentsPage />);

    const form = await screen.findByRole("form", { name: "Enviar documento" });
    const file = new File(["Seja gentil."], "conduta.txt", { type: "text/plain" });
    await userEvent.type(within(form).getByLabelText("Nome do documento"), "Código de conduta");
    await userEvent.selectOptions(within(form).getByLabelText("Área"), "p1");
    await userEvent.upload(within(form).getByLabelText(/^Arquivo/), file);
    await userEvent.click(within(form).getByRole("button", { name: "Enviar documento" }));

    expect(uploadDocument).toHaveBeenCalledWith({ name: "Código de conduta", areaId: "p1", categoryId: undefined, file });
    expect(await screen.findByText('"Código de conduta" publicado e dividido em 3 trechos para a busca.')).toBeInTheDocument();
    expect(screen.getByRole("row", { name: /Código de conduta/ })).toBeInTheDocument();
  });

  it("recusa arquivo de outro formato antes de enviar", async () => {
    render(<DocumentsPage />);

    const form = await screen.findByRole("form", { name: "Enviar documento" });
    await userEvent.type(within(form).getByLabelText("Nome do documento"), "Planilha");
    await userEvent.selectOptions(within(form).getByLabelText("Área"), "f1");
    await userEvent.upload(within(form).getByLabelText(/^Arquivo/), new File(["x"], "dados.xlsx"), { applyAccept: false });
    await userEvent.click(within(form).getByRole("button", { name: "Enviar documento" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Envie um arquivo DOCX, TXT ou MD.");
    expect(uploadDocument).not.toHaveBeenCalled();
  });

  it("mostra o erro da API e exclui documento", async () => {
    vi.mocked(downloadDocument).mockRejectedValue(new ApiError("Documento não encontrado.", 404));
    vi.mocked(deleteDocument).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<DocumentsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Baixar Reembolso" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Documento não encontrado.");

    await userEvent.click(screen.getByRole("button", { name: "Excluir Reembolso" }));
    expect(deleteDocument).toHaveBeenCalledWith("d2");
    expect(await screen.findByText('"Reembolso" excluído.')).toBeInTheDocument();
    expect(screen.queryByRole("row", { name: /Reembolso/ })).not.toBeInTheDocument();
  });

  it("colaborador envia para a própria área e o documento vai para o gestor", async () => {
    loginAsPedro();
    vi.mocked(listDocuments).mockResolvedValue([manual]);
    vi.mocked(uploadDocument).mockResolvedValue({
      ...manual, id: "d3", name: "Deploy", uploaded_by_id: "pedro", status: "pending_supervisor",
      current_reviewer_name: "Juliana Rocha",
    });
    render(<DocumentsPage />);

    const form = await screen.findByRole("form", { name: "Enviar documento" });
    expect(within(form).getByText("Pessoas e Cultura")).toBeInTheDocument();
    expect(within(form).queryByLabelText("Área")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Filtrar por área")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Excluir Manual de férias" })).not.toBeInTheDocument();

    const file = new File(["Passos"], "deploy.md");
    await userEvent.type(within(form).getByLabelText("Nome do documento"), "Deploy");
    await userEvent.upload(within(form).getByLabelText(/^Arquivo/), file);
    await userEvent.click(within(form).getByRole("button", { name: "Enviar documento" }));

    expect(uploadDocument).toHaveBeenCalledWith({ name: "Deploy", areaId: undefined, categoryId: undefined, file });
    expect(await screen.findByText('"Deploy" enviado para aprovação de Juliana Rocha.')).toBeInTheDocument();
    const row = screen.getByRole("row", { name: /Deploy/ });
    expect(row).toHaveTextContent("Aguardando gestor");
    expect(row).toHaveTextContent("Com Juliana Rocha");
    expect(within(row).getByRole("button", { name: "Excluir Deploy" })).toBeInTheDocument();
  });

  it("autor vê o motivo da devolução e envia o arquivo corrigido", async () => {
    loginAsPedro();
    const rejected: DocumentItem = {
      ...manual, id: "d4", name: "Deploy", uploaded_by_id: "pedro", status: "rejected",
      rejection_reason: "Faltou o rollback",
    };
    vi.mocked(listDocuments).mockResolvedValue([rejected]);
    vi.mocked(replaceDocumentFile).mockResolvedValue({
      ...rejected, status: "pending_supervisor", rejection_reason: null, current_reviewer_name: "Juliana Rocha",
    });
    render(<DocumentsPage />);

    const row = await screen.findByRole("row", { name: /Deploy/ });
    expect(row).toHaveTextContent("Devolvido");
    expect(row).toHaveTextContent("Motivo: Faltou o rollback");

    await userEvent.click(within(row).getByRole("button", { name: "Enviar arquivo corrigido de Deploy" }));
    const fixed = new File(["Com rollback"], "deploy.md");
    await userEvent.upload(screen.getByLabelText("Arquivo corrigido"), fixed);

    expect(replaceDocumentFile).toHaveBeenCalledWith("d4", fixed);
    expect(await screen.findByText('"Deploy" enviado para aprovação de Juliana Rocha.')).toBeInTheDocument();
    expect(screen.getByRole("row", { name: /Deploy/ })).toHaveTextContent("Aguardando gestor");
  });

  it("colaborador sem área é orientado a falar com o RH", async () => {
    loginAsPedro();
    vi.mocked(listAreas).mockResolvedValue([pessoas]);
    render(<DocumentsPage />);

    expect(await screen.findByText(/Você ainda não está em nenhuma área/)).toBeInTheDocument();
    expect(screen.getByText(/Documentos da sua área\./)).toBeInTheDocument();
  });

  it("pede uma área antes do primeiro envio", async () => {
    vi.mocked(listAreas).mockResolvedValue([]);
    vi.mocked(listDocuments).mockResolvedValue([]);
    render(<DocumentsPage />);

    expect(await screen.findByRole("link", { name: "Ir para Áreas" })).toHaveAttribute("href", "/areas");
    expect(screen.getByText("Nenhum documento enviado ainda.")).toBeInTheDocument();
  });

  describe("aprovação", () => {
    const pending: DocumentItem = {
      ...manual, id: "d5", name: "Deploy", uploaded_by_id: "pedro", uploaded_by_name: "Pedro Alves",
      status: "pending_supervisor", current_reviewer_name: "Juliana Rocha",
      reviews: [{ action: "submitted", stage: "pending_supervisor", comment: null, reviewer_name: "Pedro Alves", created_at: "2026-11-10T09:00:00" }],
    };

    beforeEach(() => {
      vi.mocked(getMyPermissions).mockResolvedValue(["assessments.answer"]);
      vi.mocked(getCurrentUser).mockResolvedValue({ message: "", user: { user_id: "juliana", email: "", role: "employee", sub: "" } });
      vi.mocked(listDocuments).mockResolvedValue([manual, pending]);
      vi.mocked(listAwaitingMyReview).mockResolvedValue([pending]);
    });

    it("gestora filtra o que aguarda a aprovação dela e aprova", async () => {
      vi.mocked(approveDocument).mockResolvedValue({ ...pending, status: "pending_manager", current_reviewer_name: "Marcos Teixeira" });
      render(<DocumentsPage />);

      await userEvent.click(await screen.findByLabelText("Aguardando minha aprovação (1)"));
      expect(screen.queryByRole("row", { name: /Manual de férias/ })).not.toBeInTheDocument();
      const row = screen.getByRole("row", { name: /Deploy/ });
      expect(within(row).getByText("Histórico", { selector: "summary" })).toBeInTheDocument();
      expect(row).toHaveTextContent("Enviado por Pedro Alves");

      await userEvent.click(within(row).getByRole("button", { name: "Aprovar Deploy" }));

      expect(approveDocument).toHaveBeenCalledWith("d5");
      expect(await screen.findByText('"Deploy" aprovado e enviado para Marcos Teixeira.')).toBeInTheDocument();
      expect(screen.queryByLabelText(/Aguardando minha aprovação/)).not.toBeInTheDocument();
    });

    it("devolver exige o motivo", async () => {
      vi.mocked(rejectDocument).mockResolvedValue({ ...pending, status: "rejected", rejection_reason: "Faltou o rollback" });
      render(<DocumentsPage />);

      await userEvent.click(await screen.findByRole("button", { name: "Devolver Deploy" }));
      const form = screen.getByRole("form", { name: "Devolver Deploy" });
      const confirm = within(form).getByRole("button", { name: "Confirmar devolução" });
      expect(confirm).toBeDisabled();

      await userEvent.type(within(form).getByLabelText(/Motivo da devolução/), "Faltou o rollback");
      await userEvent.click(confirm);

      expect(rejectDocument).toHaveBeenCalledWith("d5", "Faltou o rollback");
      expect(await screen.findByText('"Deploy" devolvido para Pedro Alves.')).toBeInTheDocument();
      expect(screen.queryByRole("form", { name: "Devolver Deploy" })).not.toBeInTheDocument();
    });
  });

  describe("categorias", () => {
    const cultura = { id: "c1", name: "Cultura", documents: 1 };
    const ti = { id: "c2", name: "TI", documents: 0 };

    beforeEach(() => {
      vi.mocked(listDocumentCategories).mockResolvedValue([cultura, ti]);
      vi.mocked(listDocuments).mockResolvedValue([{ ...manual, category_id: "c1", category_name: "Cultura" }, reembolso]);
    });

    it("escolhe a categoria da lista no envio e filtra por ela", async () => {
      vi.mocked(uploadDocument).mockResolvedValue({ ...manual, id: "d9", name: "Rede", category_id: "c2", category_name: "TI" });
      render(<DocumentsPage />);

      const form = await screen.findByRole("form", { name: "Enviar documento" });
      const file = new File(["x"], "rede.md");
      await userEvent.type(within(form).getByLabelText("Nome do documento"), "Rede");
      await userEvent.selectOptions(within(form).getByLabelText("Área"), "p1");
      await userEvent.selectOptions(within(form).getByLabelText("Categoria"), "c2");
      await userEvent.upload(within(form).getByLabelText(/^Arquivo/), file);
      await userEvent.click(within(form).getByRole("button", { name: "Enviar documento" }));
      expect(uploadDocument).toHaveBeenCalledWith({ name: "Rede", areaId: "p1", categoryId: "c2", file });

      await userEvent.selectOptions(screen.getByLabelText("Filtrar por categoria"), "c1");
      expect(screen.getByRole("row", { name: /Manual de férias/ })).toHaveTextContent("Cultura");
      expect(screen.queryByRole("row", { name: /Reembolso/ })).not.toBeInTheDocument();
      expect(screen.queryByRole("row", { name: /Rede/ })).not.toBeInTheDocument();
    });

    it("só quem tem permissão vê o gerenciador de categorias", async () => {
      vi.mocked(getMyPermissions).mockResolvedValue(["documents.create", "document_categories.create"]);
      const { unmount } = render(<DocumentsPage />);

      await userEvent.click(await screen.findByRole("button", { name: "Categorias" }));
      expect(screen.getByRole("region", { name: "Categorias da documentação" })).toBeInTheDocument();
      unmount();

      loginAsPedro();
      render(<DocumentsPage />);
      await screen.findByRole("form", { name: "Enviar documento" });
      expect(screen.queryByRole("button", { name: "Categorias" })).not.toBeInTheDocument();
    });
  });

  it("abre o documento para ler sem baixar e fecha", async () => {
    vi.mocked(readDocument).mockResolvedValue({
      id: "d2", name: "Reembolso", file_name: "reembolso.txt", format: "text", content: "Envie a nota em até 30 dias.",
    });
    render(<DocumentsPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Ler Reembolso" }));
    expect(await screen.findByText("Envie a nota em até 30 dias.")).toBeInTheDocument();
    expect(readDocument).toHaveBeenCalledWith("d2");
    expect(downloadDocument).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Fechar" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("pergunta à documentação na área filtrada e lê o documento do trecho", async () => {
    vi.mocked(searchDocuments).mockResolvedValue([{
      document_id: "d2", document_name: "Reembolso", area_name: "Financeiro",
      content: "Envie a nota fiscal em até 30 dias.", similarity: 0.71,
    }]);
    vi.mocked(readDocument).mockResolvedValue({
      id: "d2", name: "Reembolso", file_name: "reembolso.txt", format: "text", content: "Texto completo do reembolso.",
    });
    const user = userEvent.setup();
    render(<DocumentsPage />);

    await user.selectOptions(await screen.findByLabelText("Filtrar por área"), "f1");
    const search = screen.getByRole("region", { name: "Pergunte à documentação" });
    await user.type(within(search).getByLabelText("Sua pergunta"), "prazo do reembolso");
    await user.click(within(search).getByRole("button", { name: "Perguntar" }));
    expect(searchDocuments).toHaveBeenCalledWith("prazo do reembolso", { areaId: "f1", categoryId: undefined });

    await user.click(await within(search).findByRole("button", { name: "Abrir Reembolso" }));
    expect(await screen.findByText("Texto completo do reembolso.")).toBeInTheDocument();
    expect(readDocument).toHaveBeenCalledWith("d2");
  });

  it("abre pelo ID o documento publicado depois que a tela foi aberta", async () => {
    const novo: DocumentItem = { ...manual, id: "d9", name: "Checklist de deploy", file_name: "deploy.md" };
    vi.mocked(searchDocuments).mockResolvedValue([{
      document_id: "d9", document_name: "Checklist de deploy", area_name: "Pessoas e Cultura",
      content: "Rode os testes antes do deploy.", similarity: 0.56,
    }]);
    vi.mocked(getDocument).mockResolvedValue(novo);
    vi.mocked(readDocument).mockResolvedValue({
      id: "d9", name: "Checklist de deploy", file_name: "deploy.md", format: "markdown", content: "Passo a passo do deploy.",
    });
    const user = userEvent.setup();
    render(<DocumentsPage />);

    const search = await screen.findByRole("region", { name: "Pergunte à documentação" });
    await user.type(within(search).getByLabelText("Sua pergunta"), "como faço o deploy?");
    await user.click(within(search).getByRole("button", { name: "Perguntar" }));
    await user.click(await within(search).findByRole("button", { name: "Abrir Checklist de deploy" }));

    expect(getDocument).toHaveBeenCalledWith("d9");
    expect(await screen.findByText("Passo a passo do deploy.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Fechar" }));
    expect(within(screen.getByRole("table")).getByRole("row", { name: /Checklist de deploy/ })).toBeInTheDocument();
  });

  it("tira dos trechos da busca o documento excluído na tabela", async () => {
    vi.mocked(searchDocuments).mockResolvedValue([{
      document_id: "d2", document_name: "Reembolso", area_name: "Financeiro",
      content: "Envie a nota fiscal em até 30 dias.", similarity: 0.71,
    }]);
    vi.mocked(deleteDocument).mockResolvedValue(undefined);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<DocumentsPage />);

    const search = await screen.findByRole("region", { name: "Pergunte à documentação" });
    await user.type(within(search).getByLabelText("Sua pergunta"), "prazo do reembolso");
    await user.click(within(search).getByRole("button", { name: "Perguntar" }));
    expect(await within(search).findByRole("button", { name: "Abrir Reembolso" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Excluir Reembolso" }));
    expect(await within(search).findByText(/Nenhum trecho encontrado/)).toBeInTheDocument();
    expect(within(search).queryByRole("button", { name: "Abrir Reembolso" })).not.toBeInTheDocument();
  });
});
