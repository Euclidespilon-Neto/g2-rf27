import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { UserMenu } from "./UserMenu";
import { initialsFrom, roleLabel } from "./userMenuHelpers";

describe("UserMenu", () => {
  it("mostra nome, papel e iniciais do usuário", () => {
    render(
      <UserMenu name="Maria Clara Souza" email="maria@empresa.com" role="admin" onSignOut={() => {}} />,
    );

    expect(screen.getByText("Maria Clara Souza")).toBeInTheDocument();
    expect(screen.getByText("Administrador")).toBeInTheDocument();
    expect(screen.getByText("MS")).toBeInTheDocument();
  });

  it("abre o menu e chama onSignOut ao clicar em Sair", async () => {
    const onSignOut = vi.fn();
    const user = userEvent.setup();
    render(<UserMenu name="" email="joao@empresa.com" role="employee" onSignOut={onSignOut} />);

    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /joao@empresa.com/ }));
    await user.click(screen.getByRole("menuitem", { name: "Sair" }));

    expect(onSignOut).toHaveBeenCalledTimes(1);
  });

  it("fecha o menu com Escape", async () => {
    const user = userEvent.setup();
    render(<UserMenu name="Ana" email="ana@empresa.com" role="hr" onSignOut={() => {}} />);

    await user.click(screen.getByRole("button", { name: /Ana/ }));
    expect(screen.getByRole("menu")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });
});

describe("helpers", () => {
  it("traduz papéis e gera iniciais", () => {
    expect(roleLabel("rh")).toBe("RH");
    expect(roleLabel("employee")).toBe("Colaborador");
    expect(initialsFrom("", "pedro@empresa.com")).toBe("PE");
    expect(initialsFrom("Ana", "a@b.com")).toBe("AN");
  });
});
