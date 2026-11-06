import { useEffect, useRef, useState } from "react";

import { deleteMyPhoto, loadMyPhoto, uploadMyPhoto } from "../../api/profilePhoto";
import { ApiError } from "../../api/client";
import { readStoredSession } from "../../auth/session";
import { initialsFrom, roleLabel } from "./userMenuHelpers";
import "./UserMenu.css";

const MAX_PHOTO_SIZE = 2 * 1024 * 1024;
const PHOTO_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export interface UserMenuProps {
  name: string;
  email: string;
  role: string;
  onSignOut: () => void;
}

export function UserMenu({ name, email, role, onSignOut }: UserMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [photoUrl, setPhotoUrl] = useState<string | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [photoError, setPhotoError] = useState("");
  const [photoStatus, setPhotoStatus] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const photoUrlRef = useRef<string | null>(null);
  const displayName = name || email;

  function showPhoto(blob: Blob | null) {
    if (photoUrlRef.current) URL.revokeObjectURL(photoUrlRef.current);
    const next = blob && typeof URL.createObjectURL === "function" ? URL.createObjectURL(blob) : null;
    photoUrlRef.current = next;
    setPhotoUrl(next);
  }

  useEffect(() => {
    let active = true;
    if (readStoredSession()) {
      loadMyPhoto()
        .then((blob) => { if (active) showPhoto(blob); })
        .catch((error: unknown) => {
          if (active && !(error instanceof ApiError && error.status === 404)) {
            setPhotoError("Não foi possível carregar sua foto.");
          }
        });
    }
    return () => {
      active = false;
      if (photoUrlRef.current) URL.revokeObjectURL(photoUrlRef.current);
    };
  }, []);

  async function choosePhoto(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setPhotoError("");
    setPhotoStatus("");
    if (!PHOTO_TYPES.has(file.type)) {
      setPhotoError("Escolha uma imagem JPG, PNG ou WebP.");
      return;
    }
    if (file.size > MAX_PHOTO_SIZE) {
      setPhotoError("A foto deve ter no máximo 2 MB.");
      return;
    }
    setPhotoBusy(true);
    try {
      await uploadMyPhoto(file);
      showPhoto(await loadMyPhoto());
      setPhotoStatus("Foto atualizada.");
    } catch (error) {
      setPhotoError(error instanceof ApiError && error.status === 413
        ? "A foto deve ter no máximo 2 MB."
        : "Não foi possível salvar a foto. Tente novamente.");
    } finally {
      setPhotoBusy(false);
    }
  }

  async function removePhoto() {
    setPhotoBusy(true);
    setPhotoError("");
    setPhotoStatus("");
    try {
      await deleteMyPhoto();
      showPhoto(null);
      setPhotoStatus("Foto removida.");
    } catch {
      setPhotoError("Não foi possível remover a foto. Tente novamente.");
    } finally {
      setPhotoBusy(false);
    }
  }

  const avatar = photoUrl
    ? <img src={photoUrl} alt="" />
    : initialsFrom(name, email);

  useEffect(() => {
    if (!isOpen) return;

    function handleClick(event: MouseEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }

    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") setIsOpen(false);
    }

    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, [isOpen]);

  return (
    <div className="user-menu" ref={containerRef}>
      <button
        type="button"
        className="user-menu__trigger"
        aria-haspopup="menu"
        aria-expanded={isOpen}
        aria-controls="user-menu-list"
        onClick={() => setIsOpen((open) => !open)}
      >
        <span className="user-menu__avatar" aria-hidden="true">
          {avatar}
        </span>
        <span className="user-menu__identity">
          <strong>{displayName}</strong>
          <small>{roleLabel(role)}</small>
        </span>
      </button>

      {isOpen && (
        <div className="user-menu__list" id="user-menu-list" role="menu">
          <div className="user-menu__details">
            <span className="user-menu__avatar user-menu__avatar--large" aria-hidden="true">{avatar}</span>
            <div className="user-menu__details-text">
              <strong>{displayName}</strong>
              <span>{email}</span>
            </div>
          </div>
          <input ref={fileInputRef} className="user-menu__file-input" type="file"
            accept="image/jpeg,image/png,image/webp" aria-label="Escolher foto de perfil"
            onChange={choosePhoto} />
          <button type="button" role="menuitem" className="user-menu__item"
            disabled={photoBusy} onClick={() => fileInputRef.current?.click()}>
            {photoBusy ? "Salvando foto..." : photoUrl ? "Substituir foto" : "Adicionar foto"}
          </button>
          {photoUrl && <button type="button" role="menuitem" className="user-menu__item"
            disabled={photoBusy} onClick={removePhoto}>Remover foto</button>}
          {photoError && <p className="user-menu__feedback user-menu__feedback--error" role="alert">{photoError}</p>}
          {photoStatus && <p className="user-menu__feedback" role="status">{photoStatus}</p>}
          <button
            type="button"
            role="menuitem"
            className="user-menu__item"
            onClick={onSignOut}
          >
            Sair
          </button>
        </div>
      )}
    </div>
  );
}
