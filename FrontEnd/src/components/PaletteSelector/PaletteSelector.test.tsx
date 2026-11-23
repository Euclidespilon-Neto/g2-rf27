import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { applyPalette, PALETTE_STORAGE_KEY, storedPalette } from "../../theme/palettes";
import { PaletteSelector } from "./PaletteSelector";

afterEach(() => {
  window.localStorage.clear();
  delete document.documentElement.dataset.palette;
});

describe("PaletteSelector", () => {
  it("lista as paletas, marca a ativa e troca pela escolhida", async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(<PaletteSelector palette="mint" onChange={onChange} />);

    await user.click(screen.getByRole("button", { name: "Escolher paleta de cores" }));
    const options = screen.getAllByRole("menuitemradio");
    expect(options).toHaveLength(5);
    expect(screen.getByRole("menuitemradio", { name: /Menta CultureOS/ })).toHaveAttribute("aria-checked", "true");

    await user.click(screen.getByRole("menuitemradio", { name: /Oceano Índigo/ }));
    expect(onChange).toHaveBeenCalledWith("ocean");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("fecha com Escape e com clique fora", async () => {
    const user = userEvent.setup();
    render(<><PaletteSelector palette="mint" onChange={vi.fn()} /><p>fora</p></>);
    const trigger = screen.getByRole("button", { name: "Escolher paleta de cores" });

    await user.click(trigger);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    await user.click(trigger);
    await user.click(screen.getByText("fora"));
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("aplica a paleta no documento e lembra dela no localStorage", () => {
    expect(storedPalette()).toBe("mint");

    applyPalette("violet");

    expect(document.documentElement.dataset.palette).toBe("violet");
    expect(window.localStorage.getItem(PALETTE_STORAGE_KEY)).toBe("violet");
    expect(storedPalette()).toBe("violet");

    window.localStorage.setItem(PALETTE_STORAGE_KEY, "inexistente");
    expect(storedPalette()).toBe("mint");
  });
});
