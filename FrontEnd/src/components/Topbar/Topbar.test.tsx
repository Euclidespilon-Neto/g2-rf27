import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { listNotifications } from "../../api/notifications";
import { Topbar } from "./Topbar";

vi.mock("../../api/notifications", () => ({ listNotifications: vi.fn() }));

beforeEach(() => vi.resetAllMocks());

describe("Topbar", () => {
  it("mostra avaliações pendentes e metas próximas com links úteis", async () => {
    vi.mocked(listNotifications).mockResolvedValue([
      { id: "assessment-a1", text: "Avaliação de Ana Souza pendente", detail: "Responder avaliação 360°", href: "/assessments" },
      { id: "goal-g1", text: "Meta com prazo próximo: Concluir plano", detail: "Prazo: 01/11/2026", href: "/goals" },
    ]);
    const user = userEvent.setup();
    render(<Topbar title="Visão geral" userEmail="ana@example.com" theme="light" onToggleTheme={vi.fn()} />);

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
    render(<Topbar title="Colaboradores" userEmail="ana@example.com" theme="light" onToggleTheme={onToggleTheme} />);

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
    render(<Topbar title="Visão geral" userEmail="ana@example.com" theme="light" onToggleTheme={vi.fn()} />);

    await waitFor(() => expect(listNotifications).toHaveBeenCalledTimes(1));
    await user.click(screen.getByRole("button", { name: "Notificações" }));
    expect(await screen.findByRole("link", { name: /Avaliação de Ana pendente/ })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Fechar notificações" }));
    await user.click(screen.getByRole("button", { name: "Notificações" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível carregar as notificações");
    expect(screen.queryByRole("link", { name: /Avaliação de Ana pendente/ })).not.toBeInTheDocument();
  });
});
