import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import { readDocument, type DocumentItem } from "../api/documents";
import { DocumentReader } from "./DocumentReader";

vi.mock("../api/documents", () => ({ readDocument: vi.fn() }));

const guia: DocumentItem = {
  id: "d1", name: "Guia de deploy", area_id: "t", area_name: "Tecnologia", file_name: "guia.md",
  content_type: "text/markdown", size_bytes: 10, chunk_count: 1, uploaded_by_id: "p", status: "published",
  created_at: "2026-11-10T10:00:00",
};

beforeEach(() => vi.resetAllMocks());

describe("DocumentReader", () => {
  it("mostra o Markdown formatado sem interpretar HTML", async () => {
    vi.mocked(readDocument).mockResolvedValue({
      id: "d1", name: "Guia de deploy", file_name: "guia.md", format: "markdown",
      content: "# Passos\n- Rodar **testes**\n<script>alert(1)</script>",
    });
    render(<DocumentReader document={guia} onDownload={vi.fn()} onClose={vi.fn()} />);

    expect(screen.getByRole("dialog", { name: "Guia de deploy" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Passos" })).toBeInTheDocument();
    expect(screen.getByText("testes").tagName).toBe("STRONG");
    expect(screen.getByText("<script>alert(1)</script>")).toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();
  });

  it("mostra o DOCX em parágrafos, baixa e fecha com Esc", async () => {
    const onDownload = vi.fn();
    const onClose = vi.fn();
    vi.mocked(readDocument).mockResolvedValue({
      id: "d1", name: "Férias", file_name: "ferias.docx", format: "text", content: "Trinta dias.\nDivididos em três.",
    });
    render(<DocumentReader document={{ ...guia, file_name: "ferias.docx" }} onDownload={onDownload} onClose={onClose} />);

    expect(await screen.findByText("Divididos em três.")).toBeInTheDocument();
    expect(screen.getByText(/sem a formatação original/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Baixar" }));
    expect(onDownload).toHaveBeenCalled();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("mostra o erro da API", async () => {
    vi.mocked(readDocument).mockRejectedValue(new ApiError("Documento não encontrado.", 404));
    render(<DocumentReader document={guia} onDownload={vi.fn()} onClose={vi.fn()} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Documento não encontrado.");
  });
});
