import { useEffect, useState } from "react";
import { listNotifications, type Notification } from "../../api/notifications";
import { Icon } from "../Icon";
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

interface TopbarProps {
  title: string;
  userEmail: string;
  theme: Theme;
  onToggleTheme: () => void;
}

export function Topbar({ title, userEmail, theme, onToggleTheme }: TopbarProps) {
  return (
    <header className="topbar">
      <div className="topbar__title"><span>Culture OS</span><strong>{title}</strong></div>
      <div className="topbar__actions">
        <button className="topbar__icon-button" type="button" onClick={onToggleTheme}
          aria-label={theme === "light" ? "Ativar modo escuro" : "Ativar modo claro"}
          title={theme === "light" ? "Modo escuro" : "Modo claro"}>
          <Icon name={theme === "light" ? "moon" : "sun"} />
        </button>
        <Notifications />
        <div className="topbar__user" title={userEmail}>
          <span className="topbar__avatar" aria-hidden="true">{userEmail.charAt(0).toUpperCase()}</span>
          <span>{userEmail}</span>
        </div>
      </div>
    </header>
  );
}
