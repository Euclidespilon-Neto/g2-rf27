import { useEffect, useState } from "react";
import { listPendingAssessments } from "../../api/assessments";
import { listGoals } from "../../api/goals";
import { Icon } from "../Icon";
import "./Topbar.css";

export type Theme = "light" | "dark";

interface Notification {
  id: string;
  text: string;
  detail: string;
  href: string;
}

function Notifications({ userId }: { userId: string }) {
  const [isOpen, setIsOpen] = useState(false);
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.allSettled([listPendingAssessments(), listGoals(userId)]).then(([assessments, goals]) => {
      if (!active) return;
      const next: Notification[] = [];
      const pending = assessments.status === "fulfilled" && Array.isArray(assessments.value) ? assessments.value : null;
      const userGoals = goals.status === "fulfilled" && Array.isArray(goals.value) ? goals.value : null;
      if (pending) {
        next.push(...pending.map((assessment) => ({
          id: `assessment-${assessment.assessment_id}`,
          text: `Avaliação de ${assessment.employee_name} pendente`,
          detail: "Responder avaliação 360°",
          href: "/assessments",
        })));
      }
      if (userGoals) {
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const lastDay = new Date(today);
        lastDay.setDate(lastDay.getDate() + 7);
        next.push(...userGoals.filter((goal) => goal.status === "active" && goal.due_date && new Date(`${goal.due_date}T12:00:00`) <= lastDay)
          .map((goal) => ({
            id: `goal-${goal.id}`,
            text: `Meta com prazo próximo: ${goal.title}`,
            detail: `Prazo: ${new Date(`${goal.due_date}T12:00:00`).toLocaleDateString("pt-BR")}`,
            href: "/goals",
          })));
      }
      setItems(next);
      setError(!pending || !userGoals ? "Algumas notificações não puderam ser carregadas." : "");
      setLoading(false);
    });
    return () => { active = false; };
  }, [userId, refresh]);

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
  userId: string;
  userEmail: string;
  theme: Theme;
  onToggleTheme: () => void;
}

export function Topbar({ title, userId, userEmail, theme, onToggleTheme }: TopbarProps) {
  return (
    <header className="topbar">
      <div className="topbar__title"><span>Culture OS</span><strong>{title}</strong></div>
      <div className="topbar__actions">
        <button className="topbar__icon-button" type="button" onClick={onToggleTheme}
          aria-label={theme === "light" ? "Ativar modo escuro" : "Ativar modo claro"}
          title={theme === "light" ? "Modo escuro" : "Modo claro"}>
          <Icon name={theme === "light" ? "moon" : "sun"} />
        </button>
        <Notifications userId={userId} />
        <div className="topbar__user" title={userEmail}>
          <span className="topbar__avatar" aria-hidden="true">{userEmail.charAt(0).toUpperCase()}</span>
          <span>{userEmail}</span>
        </div>
      </div>
    </header>
  );
}
