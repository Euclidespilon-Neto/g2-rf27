import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  createOccurrence,
  deleteOccurrence,
  getMonthSummary,
  listOccurrences,
  updateOccurrence,
  type AttendanceSummaryRow,
  type Occurrence,
} from "../api/attendance";
import { useCurrentUser } from "../hooks/useCurrentUser";
import { usePermissions } from "../hooks/usePermissions";
import { AttendancePage } from "./AttendancePage";

vi.mock("../api/attendance", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../api/attendance")>()),
  getMonthSummary: vi.fn(),
  listOccurrences: vi.fn(),
  createOccurrence: vi.fn(),
  updateOccurrence: vi.fn(),
  deleteOccurrence: vi.fn(),
}));
vi.mock("../hooks/useCurrentUser", () => ({ useCurrentUser: vi.fn() }));
vi.mock("../hooks/usePermissions", () => ({ usePermissions: vi.fn() }));

const row = (id: string, name: string, extra: Partial<AttendanceSummaryRow> = {}): AttendanceSummaryRow => ({
  employee_id: id, employee_name: name, area_name: "Tecnologia", planned_hours: 160,
  absence_hours: 0, justified_absence_hours: 0, unjustified_absence_hours: 0, lateness_hours: 0,
  absenteeism_percentage: 0, occurrences_count: 0, ...extra,
});

const occurrence = (id: string, employeeId: string, name: string): Occurrence => ({
  id, employee_id: employeeId, employee_name: name, occurrence_date: "2026-11-03",
  occurrence_type: "absence", duration_hours: 8, is_justified: false, notes: "Sem aviso.",
  registered_by_name: "Helena Prado", created_at: "2026-11-03T12:00:00",
});

const ROWS = [
  row("ana", "Ana Lima", { absence_hours: 8, unjustified_absence_hours: 8, absenteeism_percentage: 5, occurrences_count: 1 }),
  row("helena", "Helena Prado", { planned_hours: null, absenteeism_percentage: null }),
];

function setup(permissions: string[], role = "hr") {
  vi.mocked(useCurrentUser).mockReturnValue({ id: "helena", email: "helena@exemplo.cultureos.com", role });
  vi.mocked(usePermissions).mockReturnValue(new Set(permissions));
  render(<AttendancePage />);
}

describe("AttendancePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(getMonthSummary).mockResolvedValue(ROWS);
    vi.mocked(listOccurrences).mockImplementation(async (employeeId) =>
      employeeId === "ana" ? [occurrence("o-ana", "ana", "Ana Lima")] : [occurrence("o-hel", "helena", "Helena Prado")]);
  });

  it("mostra o resumo do mês e começa pelas ocorrências da própria pessoa", async () => {
    setup([]);

    const summary = await screen.findByRole("region", { name: "Resumo do mês" });
    expect(within(summary).getByText("Ana Lima")).toBeInTheDocument();
    expect(within(summary).getByText("5,0%")).toBeInTheDocument();
    expect(within(summary).getByText("8 h sem justificativa")).toBeInTheDocument();
    expect(within(summary).getByText("Sem carga horária")).toBeInTheDocument();

    const own = await screen.findByRole("region", { name: "Ocorrências de Helena Prado" });
    expect(await within(own).findByText("03/11/2026 · Falta · 8 h")).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Lançar ocorrência" })).not.toBeInTheDocument();
  });

  it("não deixa alterar a própria presença, mesmo com permissão", async () => {
    setup(["attendance.update", "attendance.delete"]);

    const own = await screen.findByRole("region", { name: "Ocorrências de Helena Prado" });
    await within(own).findByText("Sem aviso.");
    expect(within(own).queryByRole("button", { name: /Alterar/ })).not.toBeInTheDocument();
  });

  it("não mostra ações de registro a quem não é do RH, mesmo com permissão no grupo", async () => {
    const user = userEvent.setup();
    setup(["attendance.create", "attendance.update", "attendance.delete"], "employee");

    await user.click(await screen.findByRole("button", { name: "Ver ocorrências de Ana Lima" }));
    const panel = await screen.findByRole("region", { name: "Ocorrências de Ana Lima" });
    expect(within(panel).queryByRole("button", { name: /Alterar ocorrência/ })).not.toBeInTheDocument();
    expect(within(panel).queryByRole("button", { name: /Excluir ocorrência/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Lançar ocorrência" })).not.toBeInTheDocument();
  });

  it("mostra estados vazios e falhas de carregamento", async () => {
    vi.mocked(getMonthSummary).mockResolvedValueOnce([]);
    setup([]);
    expect(await screen.findByText("Nenhum colaborador disponível para este mês.")).toBeInTheDocument();
  });

  it("mostra erro quando o resumo do mês falha", async () => {
    vi.mocked(getMonthSummary).mockRejectedValueOnce(new Error("indisponível"));
    setup([]);
    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar a presença do mês.");
    expect(screen.getByText("Não foi possível mostrar o resumo do mês.")).toBeInTheDocument();
  });

  it("lança uma ocorrência para a pessoa escolhida", async () => {
    vi.mocked(createOccurrence).mockResolvedValue(occurrence("o-new", "ana", "Ana Lima"));
    const user = userEvent.setup();
    setup(["attendance.create"]);

    await user.click(await screen.findByRole("button", { name: "Ver ocorrências de Ana Lima" }));
    const form = screen.getByRole("form", { name: "Lançar ocorrência" });
    expect(within(form).getByRole("combobox", { name: "Colaborador" })).toHaveValue("ana");
    expect(within(form).queryByRole("option", { name: "Helena Prado" })).not.toBeInTheDocument();

    await user.selectOptions(within(form).getByRole("combobox", { name: "Tipo" }), "lateness");
    await user.clear(within(form).getByRole("spinbutton", { name: "Horas" }));
    await user.type(within(form).getByRole("spinbutton", { name: "Horas" }), "1");
    await user.click(within(form).getByRole("checkbox", { name: /Justificada/ }));
    await user.click(within(form).getByRole("button", { name: "Lançar" }));

    await waitFor(() => expect(createOccurrence).toHaveBeenCalledWith("ana", expect.objectContaining({
      occurrence_type: "lateness", duration_hours: 1, is_justified: true, notes: null,
    })));
    expect(await screen.findByRole("status")).toHaveTextContent("Ocorrência lançada para Ana Lima.");
  });

  it("altera e exclui a ocorrência de outra pessoa", async () => {
    vi.mocked(updateOccurrence).mockResolvedValue(occurrence("o-ana", "ana", "Ana Lima"));
    vi.mocked(deleteOccurrence).mockResolvedValue();
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    setup(["attendance.update", "attendance.delete"]);

    await user.click(await screen.findByRole("button", { name: "Ver ocorrências de Ana Lima" }));
    await user.click(await screen.findByRole("button", { name: "Alterar ocorrência de 03/11/2026" }));
    const form = screen.getByRole("form", { name: "Alterar ocorrência" });
    expect(within(form).getByRole("combobox", { name: "Colaborador" })).toBeDisabled();
    await user.click(within(form).getByRole("checkbox", { name: /Justificada/ }));
    await user.click(within(form).getByRole("button", { name: "Salvar alteração" }));
    await waitFor(() => expect(updateOccurrence).toHaveBeenCalledWith("o-ana", expect.objectContaining({ is_justified: true })));

    await user.click(await screen.findByRole("button", { name: "Excluir ocorrência de 03/11/2026" }));
    expect(deleteOccurrence).toHaveBeenCalledWith("o-ana");
    expect(await screen.findByRole("status")).toHaveTextContent("Ocorrência excluída.");
  });
});
