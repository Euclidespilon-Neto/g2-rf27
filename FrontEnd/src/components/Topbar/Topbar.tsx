import { Icon } from "../Icon";
import "./Topbar.css";

export type Theme = "light" | "dark";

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
        <div className="topbar__user" title={userEmail}>
          <span className="topbar__avatar" aria-hidden="true">{userEmail.charAt(0).toUpperCase()}</span>
          <span>{userEmail}</span>
        </div>
      </div>
    </header>
  );
}
