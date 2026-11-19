import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiRequest } from "./client";
import { searchDocuments } from "./documents";

vi.mock("./client", () => ({ apiDownload: vi.fn(), apiRequest: vi.fn() }));

const result = {
  document_id: "d1", document_name: "Checklist de deploy", area_name: "Tecnologia",
  content: "Rode os testes antes do deploy.", similarity: 0.82,
};

describe("searchDocuments", () => {
  beforeEach(() => {
    vi.mocked(apiRequest).mockResolvedValue({ results: [result] });
  });

  it("envia a pergunta para a busca e devolve os trechos", async () => {
    await expect(searchDocuments("como faço o deploy?")).resolves.toEqual([result]);
    expect(apiRequest).toHaveBeenCalledWith(
      "/documents/search",
      { method: "POST", body: JSON.stringify({ question: "como faço o deploy?", area_id: null, category_id: null }) },
      { authenticated: true },
    );
  });

  it("filtra pela área e pela categoria quando informadas", async () => {
    await searchDocuments("férias", { areaId: "a1", categoryId: "c1" });
    const [, init] = vi.mocked(apiRequest).mock.calls[0];
    expect(JSON.parse(String(init?.body))).toEqual({ question: "férias", area_id: "a1", category_id: "c1" });
  });
});
