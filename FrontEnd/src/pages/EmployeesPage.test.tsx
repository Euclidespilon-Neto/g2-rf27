import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { getEmployee, listEmployees, setEmployeeActive, updateEmployee } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { EmployeesPage } from "./EmployeesPage";

vi.mock("../api/people", () => ({
  getEmployee: vi.fn(), listEmployees: vi.fn(), setEmployeeActive: vi.fn(), updateEmployee: vi.fn(),
}));
vi.mock("../api/permissions", () => ({ getMyPermissions: vi.fn() }));

const employees = [
  { id: "1", full_name: "Ana Souza", email: "ana@example.com", department: "Produto", position: "Analista", is_active: true, created_at: "2026-01-01" },
  { id: "2", full_name: "Bruno Lima", email: "bruno@example.com", department: "Tecnologia", position: "Desenvolvedor", is_active: false, created_at: "2026-01-02" },
];

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(getMyPermissions).mockResolvedValue(["employees.view", "employees.create"]);
});

describe("EmployeesPage", () => {
  it("lista colaboradores reais, busca e filtra sem mostrar dados sensíveis", async () => {
    vi.mocked(listEmployees).mockResolvedValue(employees);
    const user = userEvent.setup();
    render(<EmployeesPage />);

    const table = await screen.findByRole("table");
    expect(within(table).getByText("Ana Souza")).toBeInTheDocument();
    expect(within(table).getByText("Bruno Lima")).toBeInTheDocument();
    expect(screen.getByText("2", { selector: "strong" })).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Novo colaborador" })).toHaveAttribute("href", "/employees/new");
    expect(table).not.toHaveTextContent("CPF");

    await user.type(screen.getByRole("searchbox", { name: "Buscar colaboradores" }), "produto");
    expect(within(table).getByText("Ana Souza")).toBeInTheDocument();
    expect(within(table).queryByText("Bruno Lima")).not.toBeInTheDocument();

    await user.clear(screen.getByRole("searchbox", { name: "Buscar colaboradores" }));
    await user.selectOptions(screen.getByRole("combobox", { name: "Situação" }), "inactive");
    expect(within(table).getByText("Bruno Lima")).toBeInTheDocument();
    expect(within(table).queryByText("Ana Souza")).not.toBeInTheDocument();
  });

  it("informa falha de carregamento e permite tentar novamente", async () => {
    vi.mocked(listEmployees).mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce(employees);
    const user = userEvent.setup();
    render(<EmployeesPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar os colaboradores");
    await user.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText("Ana Souza")).toBeInTheDocument();
    expect(listEmployees).toHaveBeenCalledTimes(2);
  });

  it("esconde o cadastro de quem não pode cadastrar colaboradores", async () => {
    vi.mocked(listEmployees).mockResolvedValue(employees);
    vi.mocked(getMyPermissions).mockResolvedValue(["employees.view"]);
    render(<EmployeesPage />);

    expect(await screen.findByRole("table")).toBeInTheDocument();
    await waitFor(() => expect(getMyPermissions).toHaveBeenCalled());
    expect(screen.queryByRole("link", { name: "Novo colaborador" })).not.toBeInTheDocument();
  });
});

describe("EmployeesPage: editar e desativar", () => {
  const detail = {
    ...employees[0], cpf: "52998224725", phone: null, birth_date: null, admission_date: "2026-08-01",
    monthly_working_hours: 176,
  };

  it("edita os dados do colaborador", async () => {
    vi.mocked(listEmployees).mockResolvedValue(employees);
    vi.mocked(getMyPermissions).mockResolvedValue(["employees.view", "employees.update"]);
    vi.mocked(getEmployee).mockResolvedValue(detail);
    vi.mocked(updateEmployee).mockResolvedValue({ ...detail, position: "Analista Sênior" });
    const user = userEvent.setup();
    render(<EmployeesPage />);

    await user.click(await screen.findByRole("button", { name: "Editar Ana Souza" }));
    const panel = screen.getByRole("region", { name: "Editar colaborador" });
    const position = await within(panel).findByLabelText("Cargo");
    expect(within(panel).getByLabelText("CPF")).toHaveValue("52998224725");
    expect(within(panel).getByLabelText("Data de admissão")).toHaveValue("2026-08-01");
    await user.clear(position);
    await user.type(position, "Analista Sênior");
    await user.click(within(panel).getByRole("button", { name: "Salvar alterações" }));

    expect(updateEmployee).toHaveBeenCalledWith("1", expect.objectContaining({
      position: "Analista Sênior", admission_date: "2026-08-01", monthly_working_hours: 176, cpf: "52998224725",
    }));
    expect(await screen.findByText("Dados de Ana Souza atualizados.")).toBeInTheDocument();
    expect(within(screen.getByRole("table")).getByText("Analista Sênior")).toBeInTheDocument();
  });

  it("desativa depois de confirmar e reativa", async () => {
    vi.mocked(listEmployees).mockResolvedValue(employees);
    vi.mocked(getMyPermissions).mockResolvedValue(["employees.view", "employees.delete"]);
    vi.mocked(setEmployeeActive).mockImplementation(async (id, active) => ({ ...detail, id, is_active: active }));
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<EmployeesPage />);

    await user.click(await screen.findByRole("button", { name: "Desativar Ana Souza" }));
    expect(setEmployeeActive).toHaveBeenCalledWith("1", false);
    expect(await screen.findByText("Ana Souza desativado(a).")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Reativar Bruno Lima" }));
    expect(setEmployeeActive).toHaveBeenCalledWith("2", true);
    expect(screen.queryByRole("button", { name: "Editar Ana Souza" })).not.toBeInTheDocument();
  });
});
