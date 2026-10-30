import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Sidebar } from "./Sidebar";

describe("Sidebar", () => {
  it("mostra apenas as telas existentes e indica a página atual", () => {
    render(<Sidebar currentPath="/assessments" onSignOut={vi.fn()} />);

    const navigation = screen.getByRole("navigation", { name: "Navegação principal" });
    const links = within(navigation).getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/",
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
});
