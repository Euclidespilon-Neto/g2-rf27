import { useEffect, useState } from "react";
import { Icon } from "../Icon";
import "./Sidebar.css";

const links = [
  { href: "/", label: "Visão geral", icon: "home" },
  { href: "/employees", label: "Colaboradores", icon: "people" },
  { href: "/employees/new", label: "Cadastrar colaborador", icon: "plus" },
  { href: "/goals", label: "Metas e OKRs", icon: "target" },
  { href: "/assessments", label: "Avaliação 360°", icon: "assessment" },
  { href: "/nine-box", label: "9-Box", icon: "grid" },
] as const;

interface SidebarProps {
  currentPath: string;
  onSignOut: () => void;
}

export function Sidebar({ currentPath, onSignOut }: SidebarProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const stored = window.localStorage.getItem("culture-os-sidebar-collapsed");
    setIsCollapsed(stored === "true");
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;

    window.localStorage.setItem(
      "culture-os-sidebar-collapsed",
      String(isCollapsed),
    );
  }, [isCollapsed]);

  function toggleCollapsed() {
    setIsCollapsed((prev) => !prev);
  }

  return (
    <aside className={`sidebar${isCollapsed ? " sidebar--collapsed" : ""}`}>
      <div className="sidebar__heading">
        <a
          className="sidebar__brand"
          href="/"
          aria-label="Culture OS, visão geral"
          title="Culture OS"
        >
          <span className="sidebar__mark">C</span>
          <span className="sidebar__brand-name">
            Culture<span>OS</span>
          </span>
        </a>

        <button
          className="sidebar__mobile-toggle"
          type="button"
          aria-label={isOpen ? "Fechar menu" : "Abrir menu"}
          aria-expanded={isOpen}
          aria-controls="sidebar-navigation"
          onClick={() => setIsOpen((open) => !open)}
        >
          <Icon name={isOpen ? "close" : "menu"} />
        </button>
      </div>

      <div
        id="sidebar-navigation"
        className={`sidebar__content${isOpen ? " sidebar__content--open" : ""}`}
      >
        <nav className="sidebar__nav" aria-label="Navegação principal">
          <span className="sidebar__section">Workspace</span>

          {links.map(({ href, label, icon }) => (
            <a
              key={href}
              className="sidebar__link"
              href={href}
              aria-label={label}
              title={isCollapsed ? label : undefined}
              aria-current={currentPath === href ? "page" : undefined}
            >
              <Icon name={icon} />
              <span className="sidebar__link-label">{label}</span>
              {currentPath === href && (
                <span className="sidebar__active-dot" aria-hidden="true" />
              )}
            </a>
          ))}
        </nav>

        <div className="sidebar__bottom">
          <button
            className="sidebar__link sidebar__collapse"
            type="button"
            onClick={toggleCollapsed}
            aria-label={isCollapsed ? "Expandir barra lateral" : "Recolher barra lateral"}
            title={isCollapsed ? "Expandir barra lateral" : undefined}
          >
            <Icon name={isCollapsed ? "expand" : "collapse"} />
            <span className="sidebar__link-label">
              {isCollapsed ? "Expandir menu" : "Recolher menu"}
            </span>
          </button>

          <button
            className="sidebar__link"
            type="button"
            onClick={onSignOut}
            title={isCollapsed ? "Sair" : undefined}
          >
            <Icon name="logout" />
            <span className="sidebar__link-label">Sair</span>
          </button>
        </div>
      </div>
    </aside>
  );
}
