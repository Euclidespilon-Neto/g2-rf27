import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { deleteMyPhoto, loadMyPhoto, uploadMyPhoto } from "../../api/profilePhoto";
import { ApiError } from "../../api/client";
import { createSession, storeSession } from "../../auth/session";
import { UserMenu } from "./UserMenu";

vi.mock("../../api/profilePhoto", () => ({
  loadMyPhoto: vi.fn(),
  uploadMyPhoto: vi.fn(),
  deleteMyPhoto: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  storeSession(createSession({ access_token: "test-token" }));
  Object.defineProperty(URL, "createObjectURL", { configurable: true, value: vi.fn(() => "blob:profile-photo") });
  Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
});

afterEach(() => {
  window.sessionStorage.clear();
  delete (URL as unknown as { createObjectURL?: unknown }).createObjectURL;
  delete (URL as unknown as { revokeObjectURL?: unknown }).revokeObjectURL;
});

describe("foto de perfil no menu", () => {
  it("mostra a foto no topo e no menu e permite removê-la", async () => {
    vi.mocked(loadMyPhoto).mockResolvedValue(new Blob(["foto"], { type: "image/webp" }));
    vi.mocked(deleteMyPhoto).mockResolvedValue();
    const user = userEvent.setup();
    const { container } = render(
      <UserMenu name="Gabriela" email="gabriela@example.com" role="admin" onSignOut={() => {}} />,
    );

    await waitFor(() => expect(container.querySelector(".user-menu__trigger img"))
      .toHaveAttribute("src", "blob:profile-photo"));
    await user.click(screen.getByRole("button", { name: /Gabriela/ }));
    expect(container.querySelector(".user-menu__details img"))
      .toHaveAttribute("src", "blob:profile-photo");
    await user.click(screen.getByRole("menuitem", { name: "Remover foto" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Foto removida.");
    expect(container.querySelector(".user-menu__trigger img")).toBeNull();
    expect(screen.getAllByText("GA").length).toBeGreaterThan(0);
    expect(deleteMyPhoto).toHaveBeenCalledOnce();
  });

  it("envia uma imagem e atualiza o avatar", async () => {
    vi.mocked(loadMyPhoto)
      .mockRejectedValueOnce(new ApiError("Foto não encontrada", 404))
      .mockResolvedValueOnce(new Blob(["nova foto"], { type: "image/webp" }));
    vi.mocked(uploadMyPhoto).mockResolvedValue();
    const user = userEvent.setup();
    const { container } = render(
      <UserMenu name="Gabriela" email="gabriela@example.com" role="admin" onSignOut={() => {}} />,
    );
    await user.click(screen.getByRole("button", { name: /Gabriela/ }));
    const file = new File(["png"], "foto.png", { type: "image/png" });
    await user.upload(screen.getByLabelText("Escolher foto de perfil"), file);

    await waitFor(() => expect(uploadMyPhoto).toHaveBeenCalledWith(file));
    expect(await screen.findByRole("status")).toHaveTextContent("Foto atualizada.");
    expect(container.querySelector(".user-menu__trigger img"))
      .toHaveAttribute("src", "blob:profile-photo");
  });

  it("recusa arquivos grandes antes do envio", async () => {
    vi.mocked(loadMyPhoto).mockRejectedValue(new ApiError("Foto não encontrada", 404));
    const user = userEvent.setup();
    render(<UserMenu name="Gabriela" email="gabriela@example.com" role="admin" onSignOut={() => {}} />);
    await user.click(screen.getByRole("button", { name: /Gabriela/ }));
    const file = new File([new Uint8Array(2 * 1024 * 1024 + 1)], "grande.png", { type: "image/png" });
    await user.upload(screen.getByLabelText("Escolher foto de perfil"), file);

    expect(await screen.findByRole("alert")).toHaveTextContent("no máximo 2 MB");
    expect(uploadMyPhoto).not.toHaveBeenCalled();
  });
});
