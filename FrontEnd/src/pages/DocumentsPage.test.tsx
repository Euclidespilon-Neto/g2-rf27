import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas, type Area } from "../api/areas";
import { ApiError } from "../api/client";
import {
  deleteDocument,
  downloadDocument,
  listDocuments,
  uploadDocument,
  type DocumentItem,
} from "../api/documents";
import { getMyPermissions } from "../api/permissions";
import { DocumentsPage } from "./DocumentsPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));
vi.mock("../api/documents", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../api/documents")>()),
  deleteDocument: vi.fn(),
  downloadDocument: vi.fn(),
  listDocuments: vi.fn(),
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
  chunk_count: 5, uploaded_by_id: "hr-1", created_at: "2026-11-04T10:00:00",
};
const reembolso: DocumentItem = {
  ...manual, id: "d2", name: "Reembolso", area_id: "f1", area_name: "Financeiro", file_name: "reembolso.txt", size_bytes: 800,
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listDocuments).mockResolvedValue([manual, reembolso]);
  vi.mocked(listAreas).mockResolvedValue([financeiro, pessoas]);
  vi.mocked(getMyPermissions).mockResolvedValue(["documents.view", "documents.create", "documents.delete"]);
});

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

    expect(uploadDocument).toHaveBeenCalledWith({ name: "Código de conduta", areaId: "p1", file });
    expect(await screen.findByText('"Código de conduta" enviado e dividido em 3 trechos para a busca.')).toBeInTheDocument();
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

  it("colaborador sem permissão só consulta a documentação da própria área", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["assessments.answer"]);
    vi.mocked(listDocuments).mockResolvedValue([manual]);
    render(<DocumentsPage />);

    expect(await screen.findByText("Documentos da sua área.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Baixar Manual de férias" })).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Enviar documento" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Filtrar por área")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Excluir/ })).not.toBeInTheDocument();
  });

  it("pede uma área antes do primeiro envio", async () => {
    vi.mocked(listAreas).mockResolvedValue([]);
    vi.mocked(listDocuments).mockResolvedValue([]);
    render(<DocumentsPage />);

    expect(await screen.findByRole("link", { name: "Ir para Áreas" })).toHaveAttribute("href", "/areas");
    expect(screen.getByText("Nenhum documento enviado ainda.")).toBeInTheDocument();
  });
});
