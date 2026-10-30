import { describe, expect, it } from "vitest";

import { firstNameFrom, formatLongDate, greetingFor } from "./greeting";

describe("greetingFor", () => {
  it("usa a saudação conforme o horário", () => {
    expect(greetingFor(new Date(2026, 9, 30, 8))).toBe("Bom dia");
    expect(greetingFor(new Date(2026, 9, 30, 14))).toBe("Boa tarde");
    expect(greetingFor(new Date(2026, 9, 30, 20))).toBe("Boa noite");
  });
});

describe("firstNameFrom", () => {
  it("usa o primeiro nome do cadastro", () => {
    expect(firstNameFrom("Maria Clara Souza")).toBe("Maria");
  });

  it("usa o e-mail quando não há nome", () => {
    expect(firstNameFrom(null, "joao.silva@empresa.com")).toBe("Joao");
    expect(firstNameFrom(undefined, undefined)).toBe("");
  });
});

describe("formatLongDate", () => {
  it("formata a data por extenso com inicial maiúscula", () => {
    expect(formatLongDate(new Date(2026, 9, 30))).toBe(
      "Sexta-feira, 30 de outubro de 2026",
    );
  });
});
