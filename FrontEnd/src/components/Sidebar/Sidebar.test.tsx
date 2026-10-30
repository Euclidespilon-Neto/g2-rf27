import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Sidebar } from "./Sidebar";

beforeEach(() => window.localStorage.clear());

describe("Sidebar", () => {
  it("mostra apenas as telas existentes e indica a página atual", () => {
    render(<Sidebar currentPath="/assessments" onSignOut={vi.fn()} />);

    const navigation = screen.getByRole("navigation", { name: "Navegação principal" });
    const links = within(navigation).getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/",
      "/employees",
      "/employees/new",
      "/goals",
      "/assessments",
      "/nine-box",
    ]);
    expect(within(navigation).getByRole("link", { name: "Avaliação 360°" }))
      .toHaveAttribute("aria-current", "page");
    expect(within(navigation).getByRole("link", { name: "Metas e OKRs" }))
      .not.toHaveAttribute("aria-current");
  });

  it("abre e fecha o menu e permite sair", async () => {
    const user = userEvent.setup();
    const onSignOut = vi.fn();
    render(<Sidebar currentPath="/" onSignOut={onSignOut} />);

    await user.click(screen.getByRole("button", { name: "Abrir menu" }));
    expect(screen.getByRole("button", { name: "Fechar menu" }))
      .toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("navigation", { name: "Navegação principal" }).parentElement)
      .toHaveClass("sidebar__content--open");

    await user.click(screen.getByRole("button", { name: "Sair" }));
    expect(onSignOut).toHaveBeenCalledOnce();

    await user.click(screen.getByRole("button", { name: "Fechar menu" }));
    expect(screen.getByRole("button", { name: "Abrir menu" }))
      .toHaveAttribute("aria-expanded", "false");
  });

  it("recolhe a barra lateral e mantém a preferência", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<Sidebar currentPath="/employees" onSignOut={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Recolher barra lateral" }));
    expect(screen.getByRole("complementary")).toHaveClass("sidebar--collapsed");
    expect(window.localStorage.getItem("culture-os-sidebar-collapsed")).toBe("true");
    expect(screen.getByRole("link", { name: "Colaboradores" })).toHaveAttribute("aria-current", "page");

    unmount();
    render(<Sidebar currentPath="/employees" onSignOut={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Expandir barra lateral" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Expandir barra lateral" }));
    expect(screen.getByRole("complementary")).not.toHaveClass("sidebar--collapsed");
  });
});
