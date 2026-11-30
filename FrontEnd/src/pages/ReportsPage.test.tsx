import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listAreas } from "../api/areas";
import { apiDownload, ApiError } from "../api/client";
import { getMyPermissions } from "../api/permissions";
import { ReportsPage } from "./ReportsPage";

vi.mock("../api/areas", () => ({ listAreas: vi.fn() }));
vi.mock("../api/client", () => ({
  apiDownload: vi.fn(),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(message: string, status = 0) {
      super(message);
      this.status = status;
    }
  },
}));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listAreas).mockResolvedValue([
    {
      id: "area-1",
      name: "Tecnologia",
      description: null,
      members: [],
      created_at: "2026-01-01",
      updated_at: "2026-01-01",
    },
  ]);
});

describe("ReportsPage", () => {
  it("exporta somente os relatórios permitidos", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue([
      "goals.export",
      "assessments.export",
      "assessments.view",
      "employees.export",
    ]);
    vi.mocked(apiDownload).mockResolvedValue(new Blob(["colaborador"], { type: "text/csv" }));
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:relatorio");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => undefined);
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    const user = userEvent.setup();

    render(<ReportsPage />);

    expect(await screen.findByRole("button", { name: "Exportar Metas" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Exportar Avaliações 360°" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Exportar Organograma" })).toBeInTheDocument();

    await user.selectOptions(screen.getByRole("combobox", { name: "Filtrar por área" }), "area-1");
    await user.click(screen.getByRole("button", { name: "Exportar Metas" }));

    expect(apiDownload).toHaveBeenCalledWith("/reports/goals.csv?area_id=area-1");
    expect(click).toHaveBeenCalled();
  });

  it("oculta exportações sem permissão", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["employees.view"]);

    render(<ReportsPage />);

    expect(await screen.findByText("Você não tem permissão para exportar relatórios.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Exportar/ })).not.toBeInTheDocument();
  });

  it("informa erro de carregamento", async () => {
    vi.mocked(listAreas).mockRejectedValue(new Error("offline"));
    vi.mocked(getMyPermissions).mockResolvedValue([]);

    render(<ReportsPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar as opções de relatório.");
  });

  it("exibe erro devolvido ao exportar", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["goals.export"]);
    vi.mocked(apiDownload).mockRejectedValue(new ApiError("Sem autorização", 403));

    const user = userEvent.setup();
    render(<ReportsPage />);

    await user.click(await screen.findByRole("button", { name: "Exportar Metas" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Sem autorização");
  });
});
