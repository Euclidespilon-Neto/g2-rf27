import { useEffect, useRef, useState } from "react";

import { initialsFrom, roleLabel } from "./userMenuHelpers";
import "./UserMenu.css";

export interface UserMenuProps {
  name: string;
  email: string;
  role: string;
  onSignOut: () => void;
}

export function UserMenu({ name, email, role, onSignOut }: UserMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const displayName = name || email;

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
          {initialsFrom(name, email)}
        </span>
        <span className="user-menu__identity">
          <strong>{displayName}</strong>
          <small>{roleLabel(role)}</small>
        </span>
      </button>

      {isOpen && (
        <div className="user-menu__list" id="user-menu-list" role="menu">
          <div className="user-menu__details">
            <strong>{displayName}</strong>
            <span>{email}</span>
          </div>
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
