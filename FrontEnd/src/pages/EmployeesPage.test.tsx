import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listEmployees } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { EmployeesPage } from "./EmployeesPage";

vi.mock("../api/people", () => ({ listEmployees: vi.fn() }));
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
