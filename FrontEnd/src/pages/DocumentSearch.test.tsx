import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import { searchDocuments, type DocumentSearchResult } from "../api/documents";
import { DocumentSearch } from "./DocumentSearch";

vi.mock("../api/documents", () => ({ searchDocuments: vi.fn() }));

const deploy: DocumentSearchResult = {
  document_id: "d1", document_name: "Checklist de deploy", area_name: "Tecnologia",
  content: "Rode os testes e avise o canal antes do deploy.", similarity: 0.824,
};

function setup(areaId?: string) {
  const onRead = vi.fn();
  render(<DocumentSearch areaId={areaId} onRead={onRead} />);
  return { onRead, user: userEvent.setup() };
}

async function ask(user: ReturnType<typeof userEvent.setup>, question: string) {
  await user.type(screen.getByLabelText("Sua pergunta"), question);
  await user.click(screen.getByRole("button", { name: "Perguntar" }));
}

describe("DocumentSearch", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(searchDocuments).mockResolvedValue([deploy]);
  });

  it("mostra os trechos com documento, área e semelhança e abre o documento", async () => {
    const { onRead, user } = setup("a1");
    await ask(user, "como faço o deploy?");

    expect(searchDocuments).toHaveBeenCalledWith("como faço o deploy?", { areaId: "a1", categoryId: undefined });
    const list = await screen.findByRole("list", { name: "Trechos encontrados" });
    const item = within(list).getByRole("listitem");
    expect(item).toHaveTextContent("Checklist de deploy");
    expect(item).toHaveTextContent("Tecnologia · 82% parecido");
    expect(item).toHaveTextContent("Rode os testes e avise o canal antes do deploy.");

    await user.click(within(item).getByRole("button", { name: "Abrir Checklist de deploy" }));
    expect(onRead).toHaveBeenCalledWith(deploy);
  });

  it("só deixa perguntar com pelo menos 3 caracteres", async () => {
    const { user } = setup();
    const button = screen.getByRole("button", { name: "Perguntar" });
    expect(button).toBeDisabled();

    await user.type(screen.getByLabelText("Sua pergunta"), "  ab ");
    expect(button).toBeDisabled();
    await user.type(screen.getByLabelText("Sua pergunta"), "c");
    expect(button).toBeEnabled();
  });

  it("avisa quando não encontra nada e limpa a busca", async () => {
    vi.mocked(searchDocuments).mockResolvedValue([]);
    const { user } = setup();
    await ask(user, "política de viagens");

    expect(await screen.findByRole("status")).toHaveTextContent("Nenhum trecho encontrado");
    await user.click(screen.getByRole("button", { name: "Limpar" }));
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Sua pergunta")).toHaveValue("");
  });

  it("mostra o erro da API quando a busca falha", async () => {
    vi.mocked(searchDocuments).mockRejectedValue(new ApiError("Serviço de busca indisponível.", 503));
    const { user } = setup();
    await ask(user, "como faço o deploy?");

    expect(await screen.findByRole("alert")).toHaveTextContent("Serviço de busca indisponível.");
    expect(screen.queryByRole("list", { name: "Trechos encontrados" })).not.toBeInTheDocument();
  });

  it("limpa os trechos quando o filtro de área muda e mantém a pergunta", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<DocumentSearch areaId="a1" onRead={vi.fn()} />);
    await ask(user, "como faço o deploy?");
    expect(await screen.findByRole("list", { name: "Trechos encontrados" })).toBeInTheDocument();

    rerender(<DocumentSearch areaId="a2" onRead={vi.fn()} />);
    expect(screen.queryByRole("list", { name: "Trechos encontrados" })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Sua pergunta")).toHaveValue("como faço o deploy?");

    await user.click(screen.getByRole("button", { name: "Perguntar" }));
    expect(searchDocuments).toHaveBeenLastCalledWith("como faço o deploy?", { areaId: "a2", categoryId: undefined });
  });

  it("ignora a resposta de uma busca que começou antes da troca de área", async () => {
    let answerOldArea: (results: DocumentSearchResult[]) => void = () => {};
    vi.mocked(searchDocuments).mockReturnValueOnce(new Promise((resolve) => { answerOldArea = resolve; }));
    const user = userEvent.setup();
    const { rerender } = render(<DocumentSearch areaId="a1" onRead={vi.fn()} />);
    await ask(user, "como faço o deploy?");
    expect(screen.getByRole("button", { name: "Buscando..." })).toBeDisabled();

    rerender(<DocumentSearch areaId="a2" onRead={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Perguntar" })).toBeEnabled();
    await act(async () => answerOldArea([deploy]));
    expect(screen.queryByRole("list", { name: "Trechos encontrados" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Perguntar" }));
    expect(searchDocuments).toHaveBeenLastCalledWith("como faço o deploy?", { areaId: "a2", categoryId: undefined });
    expect(await screen.findByRole("list", { name: "Trechos encontrados" })).toBeInTheDocument();
  });

  it("limpa os trechos e busca na categoria nova quando o filtro de categoria muda", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<DocumentSearch onRead={vi.fn()} />);
    await ask(user, "como faço o deploy?");
    expect(await screen.findByRole("list", { name: "Trechos encontrados" })).toBeInTheDocument();

    rerender(<DocumentSearch categoryId="c1" onRead={vi.fn()} />);
    expect(screen.queryByRole("list", { name: "Trechos encontrados" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Perguntar" }));
    expect(searchDocuments).toHaveBeenLastCalledWith("como faço o deploy?", { areaId: undefined, categoryId: "c1" });
  });
});
