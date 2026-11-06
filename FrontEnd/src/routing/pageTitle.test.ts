import { describe, expect, it } from "vitest";

import { pageTitle } from "./pageTitle";

describe("pageTitle", () => {
  it("monta o título de cada página", () => {
    expect(pageTitle("/")).toBe("Visão geral · CultureOS");
    expect(pageTitle("/goals")).toBe("Metas e OKRs · CultureOS");
    expect(pageTitle("/nine-box/")).toBe("9-Box · CultureOS");
    expect(pageTitle("/login")).toBe("Entrar · CultureOS");
    expect(pageTitle("/procedimentos")).toBe("Procedimentos · CultureOS");
  });

  it("usa o nome do sistema em rotas desconhecidas", () => {
    expect(pageTitle("/qualquer")).toBe("CultureOS");
  });
});
