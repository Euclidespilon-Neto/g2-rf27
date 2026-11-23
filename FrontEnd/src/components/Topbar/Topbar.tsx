import { useEffect, useState } from "react";
import { listNotifications, type Notification } from "../../api/notifications";
import { Icon } from "../Icon";
import { usePermissions } from "../../hooks/usePermissions";
import type { PaletteId } from "../../theme/palettes";
import { PaletteSelector } from "../PaletteSelector/PaletteSelector";
import { UserMenu } from "../UserMenu/UserMenu";
import "./Topbar.css";

export type Theme = "light" | "dark";

function Notifications() {
  const [isOpen, setIsOpen] = useState(false);
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    listNotifications()
      .then((next) => {
        if (active) {
          setItems(Array.isArray(next) ? next : []);
          setError(Array.isArray(next) ? "" : "Não foi possível carregar as notificações.");
        }
      })
      .catch(() => {
        if (active) {
          setItems([]);
          setError("Não foi possível carregar as notificações.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [refresh]);

  function toggleNotifications() {
    if (!isOpen) {
      setLoading(true);
      setRefresh((value) => value + 1);
    }
    setIsOpen(!isOpen);
  }

  return (
    <div className="topbar__notifications">
      <button className="topbar__icon-button" type="button" aria-label="Notificações"
        aria-expanded={isOpen} aria-controls="notifications-panel" onClick={toggleNotifications}>
        <Icon name="bell" />
        {items.length > 0 && <span className="topbar__badge">{items.length}</span>}
      </button>
      {isOpen && (
        <section className="topbar__panel" id="notifications-panel" aria-label="Notificações">
          <div className="topbar__panel-heading"><strong>Notificações</strong><button type="button" onClick={() => setIsOpen(false)} aria-label="Fechar notificações"><Icon name="close" size={16} /></button></div>
          {loading ? <p role="status">Carregando notificações...</p> : (
            <>
              {error && <p className="topbar__panel-error" role="alert">{error}</p>}
              {items.length === 0 ? (!error && <p>Nenhuma pendência por enquanto.</p>) : (
                <ul>{items.map((item) => <li key={item.id}><a href={item.href}><strong>{item.text}</strong><small>{item.detail}</small></a></li>)}</ul>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}

// Quem gerencia metas (gestor, RH) vê "Metas e OKRs"; o colaborador vê só "Metas".
const GOAL_MANAGEMENT = ["goals.view", "goals.create", "goals.update", "goals.delete"];

const links: { href: string; label: string; permission?: string }[] = [
  { href: "/", label: "Visão geral" },
  { href: "/rotinas", label: "Rotinas" },
  { href: "/employees", label: "Colaboradores", permission: "employees.view" },
  { href: "/goals", label: "Metas" },
  { href: "/assessments", label: "Avaliação" },
<<<<<<< HEAD
  { href: "/presenca", label: "Presença" },
=======
  { href: "/relatorios", label: "Relatórios" },
>>>>>>> 26b2011 (FEAT: Relatórios e exportações)
  { href: "/documentos", label: "Documentação" },
];

function linkLabel(href: string, label: string, permissions: Set<string> | null) {
  if (href === "/goals" && GOAL_MANAGEMENT.some((key) => permissions?.has(key))) return "Metas e OKRs";
  return label;
}

function isActive(href: string, currentPath: string) {
  return href === "/employees" ? currentPath.startsWith("/employees") : currentPath === href;
}

interface TopbarProps {
  currentPath: string;
  user: { email: string; role?: string };
  theme: Theme;
  onToggleTheme: () => void;
  palette: PaletteId;
  onChangePalette: (palette: PaletteId) => void;
  onSignOut: () => void;
}

export function Topbar({ currentPath, user, theme, onToggleTheme, palette, onChangePalette, onSignOut }: TopbarProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const permissions = usePermissions();
  const visibleLinks = links.filter(({ permission, href }) =>
    (!permission || permissions?.has(permission)) &&
    (href !== "/relatorios" || permissions?.has("goals.export") ||
      permissions?.has("employees.export") ||
      (permissions?.has("assessments.export") && permissions.has("assessments.view")))
  );

  return (
    <header className="topbar">
      <a className="topbar__brand" href="/" aria-label="Culture OS, visão geral">
        <img src="/favicon.svg" alt="" width="34" height="34" />
        <span>Culture<strong>OS</strong></span>
      </a>
      <button className="topbar__menu-toggle" type="button"
        aria-label={isMenuOpen ? "Fechar menu" : "Abrir menu"} aria-expanded={isMenuOpen}
        aria-controls="topbar-navigation" onClick={() => setIsMenuOpen((open) => !open)}>
        <Icon name={isMenuOpen ? "close" : "menu"} />
      </button>
      <nav id="topbar-navigation" className={`topbar__nav${isMenuOpen ? " topbar__nav--open" : ""}`}
        aria-label="Navegação principal">
        {visibleLinks.map(({ href, label }) => (
          <a key={href} className="topbar__link" href={href}
            aria-current={isActive(href, currentPath) ? "page" : undefined}>
            {linkLabel(href, label, permissions)}
          </a>
        ))}
      </nav>
      <div className="topbar__actions">
        <PaletteSelector palette={palette} onChange={onChangePalette} />
        <button className="topbar__icon-button" type="button" onClick={onToggleTheme}
          aria-label={theme === "light" ? "Ativar modo escuro" : "Ativar modo claro"}
          title={theme === "light" ? "Modo escuro" : "Modo claro"}>
          <Icon name={theme === "light" ? "moon" : "sun"} />
        </button>
        <Notifications />
        <UserMenu name="" email={user.email} role={user.role ?? ""} onSignOut={onSignOut} />
      </div>
    </header>
  );
}
