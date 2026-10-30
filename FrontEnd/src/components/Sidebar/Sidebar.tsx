import { useState } from "react";
import "./Sidebar.css";

const links = [
  { href: "/", label: "Visão geral" },
  { href: "/employees/new", label: "Cadastrar colaborador" },
  { href: "/goals", label: "Metas e OKRs" },
  { href: "/assessments", label: "Avaliação 360°" },
  { href: "/nine-box", label: "9-Box" },
];

interface SidebarProps {
  currentPath: string;
  onSignOut: () => void;
}

export function Sidebar({ currentPath, onSignOut }: SidebarProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <aside className="sidebar">
      <div className="sidebar__heading">
        <a className="sidebar__brand" href="/" aria-label="Culture OS, visão geral">
          Culture<span>OS</span>
        </a>
        <button
          className="sidebar__toggle"
          type="button"
          aria-label={isOpen ? "Fechar menu" : "Abrir menu"}
          aria-expanded={isOpen}
          aria-controls="sidebar-navigation"
          onClick={() => setIsOpen((open) => !open)}
        >
          {isOpen ? "✕" : "☰"}
        </button>
      </div>

      <div
        id="sidebar-navigation"
        className={`sidebar__content${isOpen ? " sidebar__content--open" : ""}`}
      >
        <nav className="sidebar__nav" aria-label="Navegação principal">
          <span className="sidebar__section">Menu</span>
          {links.map(({ href, label }) => (
            <a
              key={href}
              className="sidebar__link"
              href={href}
              aria-current={currentPath === href ? "page" : undefined}
            >
              {label}
            </a>
          ))}
        </nav>
        <button className="sidebar__signout" type="button" onClick={onSignOut}>
          Sair
        </button>
      </div>
    </aside>
  );
}
