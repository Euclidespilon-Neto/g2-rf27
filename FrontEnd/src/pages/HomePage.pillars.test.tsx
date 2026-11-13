import { render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../api/auth", () => ({
  getCurrentUser: vi.fn().mockResolvedValue({
    message: "ok",
    user: { user_id: "u1", email: "ana@empresa.com", role: "admin", sub: "ana@empresa.com" },
  }),
}));

vi.mock("../api/assessments", () => ({
  loadEvaluationSummary: vi.fn().mockResolvedValue({ total: 4, completed: 3, positioned: 2 }),
}));

vi.mock("../api/client", async (importOriginal) => {
  const original = await importOriginal<typeof import("../api/client")>();
  return {
    ...original,
    apiRequest: vi.fn((path: string) => {
      if (path.startsWith("/performance/p2/")) {
        return Promise.resolve({ percentage: 50, goals_count: 2, planned: 10, delivered: 5 });
      }
      if (path.startsWith("/attendance/p1/")) {
        return Promise.resolve({ absenteeism_percentage: 2.5, absence_hours: 4 });
      }
      return Promise.resolve([]);
    }),
  };
});

vi.mock("../auth/useAuth", () => ({ useAuth: () => ({ signOut: vi.fn() }) }));

import { HomePage } from "./HomePage";

describe("HomePage - pilares", () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(() => vi.restoreAllMocks());

  it("leva cada pilar ao seu módulo e mostra o indicador", async () => {
    render(<HomePage />);

    expect(screen.getByRole("link", { name: /Abrir Metas e OKRs/ })).toHaveAttribute("href", "/goals");
    expect(screen.getByRole("link", { name: /Abrir Avaliação 360°/ })).toHaveAttribute("href", "/assessments");
    expect(screen.getByRole("link", { name: /Abrir 9-Box/ })).toHaveAttribute("href", "/nine-box");
    expect(screen.getByRole("link", { name: /Abrir Presença/ })).toHaveAttribute("href", "/presenca");
    expect(screen.queryByText("Módulo em breve")).not.toBeInTheDocument();

    expect(await screen.findByText("3 de 4 avaliações concluídas")).toBeInTheDocument();
    expect(await screen.findByText("50% das entregas realizadas")).toBeInTheDocument();
    expect(await screen.findByText("2,5% de absenteísmo no mês")).toBeInTheDocument();

    const pillars = screen.getByText("Os quatro pilares").closest("section")!;
    expect(within(pillars).getByText("2 colaboradores no 9-Box")).toBeInTheDocument();
  });
});
