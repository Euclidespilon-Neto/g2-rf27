import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listNotifications } from "../../api/notifications";
import { getMyPermissions } from "../../api/permissions";
import { Topbar } from "./Topbar";

vi.mock("../../api/notifications", () => ({ listNotifications: vi.fn() }));
vi.mock("../../api/permissions", () => ({ getMyPermissions: vi.fn() }));

const defaultProps = {
  currentPath: "/",
  user: { email: "ana@example.com", role: "employee" },
  theme: "light" as const,
  onToggleTheme: vi.fn(),
  palette: "mint" as const,
  onChangePalette: vi.fn(),
  onSignOut: vi.fn(),
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listNotifications).mockResolvedValue([]);
  vi.mocked(getMyPermissions).mockResolvedValue(["employees.view"]);
});

describe("Topbar", () => {
  it("mostra avaliações pendentes e metas próximas com links úteis", async () => {
    vi.mocked(listNotifications).mockResolvedValue([
      { id: "assessment-a1", text: "Avaliação de Ana Souza pendente", detail: "Responder avaliação 360°", href: "/assessments" },
      { id: "goal-g1", text: "Meta com prazo próximo: Concluir plano", detail: "Prazo: 01/11/2026", href: "/goals" },
    ]);
    const user = userEvent.setup();
    render(<Topbar {...defaultProps} onToggleTheme={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByRole("link", { name: /Avaliação de Ana Souza pendente/ })).toHaveAttribute("href", "/assessments");
    expect(screen.getByRole("link", { name: /Meta com prazo próximo: Concluir plano/ })).toHaveAttribute("href", "/goals");
    expect(listNotifications).toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Fechar notificações" }));
    expect(screen.queryByRole("region", { name: "Notificações" })).not.toBeInTheDocument();
  });

  it("mostra estado vazio quando não há pendências e aciona o tema", async () => {
    vi.mocked(listNotifications).mockResolvedValue([]);
    const onToggleTheme = vi.fn();
    const user = userEvent.setup();
    render(<Topbar {...defaultProps} onToggleTheme={onToggleTheme} />);

    await user.click(screen.getByRole("button", { name: "Ativar modo escuro" }));
    expect(onToggleTheme).toHaveBeenCalledOnce();
    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByText("Nenhuma pendência por enquanto.")).toBeInTheDocument();
  });

  it("remove avisos antigos quando uma atualização falha", async () => {
    const notice = { id: "assessment-a1", text: "Avaliação de Ana pendente", detail: "Responder avaliação 360°", href: "/assessments" };
    vi.mocked(listNotifications)
      .mockResolvedValueOnce([notice])
      .mockResolvedValueOnce([notice])
      .mockRejectedValueOnce(new Error("Falha de rede"));
    const user = userEvent.setup();
    render(<Topbar {...defaultProps} onToggleTheme={vi.fn()} />);

    await waitFor(() => expect(listNotifications).toHaveBeenCalledTimes(1));
    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByRole("link", { name: /Avaliação de Ana pendente/ })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Fechar notificações" }));
    await user.click(screen.getByRole("button", { name: "Notificações" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar as notificações");
    expect(screen.queryByRole("link", { name: /Avaliação de Ana pendente/ })).not.toBeInTheDocument();
  });

  it("mostra os links das páginas e destaca a página atual", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue(["employees.view", "goals.create"]);
    render(<Topbar {...defaultProps} currentPath="/goals" />);

    const nav = screen.getByRole("navigation", { name: "Navegação principal" });
    await within(nav).findByRole("link", { name: "Colaboradores" });
    const links = within(nav).getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual([
      "Visão geral", "Rotinas", "Colaboradores", "Metas e OKRs", "Avaliação", "Documentação", "Procedimentos",
    ]);
    expect(within(nav).getByRole("link", { name: "Metas e OKRs" })).toHaveAttribute("aria-current", "page");
    expect(within(nav).getByRole("link", { name: "Visão geral" })).not.toHaveAttribute("aria-current");
  });

  it("mantém Colaboradores ativo no cadastro de colaborador", async () => {
    render(<Topbar {...defaultProps} currentPath="/employees/new" />);

    expect(await screen.findByRole("link", { name: "Colaboradores" })).toHaveAttribute("aria-current", "page");
  });

  it("esconde Colaboradores de quem não pode consultar colaboradores", async () => {
    vi.mocked(getMyPermissions).mockResolvedValue([]);
    render(<Topbar {...defaultProps} />);

    await waitFor(() => expect(getMyPermissions).toHaveBeenCalled());
    expect(screen.getByRole("link", { name: "Metas" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Metas e OKRs" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Colaboradores" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Avaliação" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Documentação" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Procedimentos" })).toHaveAttribute("href", "/procedimentos");
  });

  it("troca a paleta de cores pelo seletor", async () => {
    const onChangePalette = vi.fn();
    const user = userEvent.setup();
    render(<Topbar {...defaultProps} onChangePalette={onChangePalette} />);

    await user.click(screen.getByRole("button", { name: "Escolher paleta de cores" }));
    await user.click(screen.getByRole("menuitemradio", { name: /Âmbar Solar/ }));
    expect(onChangePalette).toHaveBeenCalledWith("amber");
  });

  it("abre o menu no celular e sai pelo menu do usuário", async () => {
    const onSignOut = vi.fn();
    const user = userEvent.setup();
    render(<Topbar {...defaultProps} onSignOut={onSignOut} />);

    const toggle = screen.getByRole("button", { name: "Abrir menu" });
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("button", { name: "Fechar menu" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /ana@example.com/ }));
    await user.click(screen.getByRole("menuitem", { name: "Sair" }));
    expect(onSignOut).toHaveBeenCalledOnce();
  });
});
