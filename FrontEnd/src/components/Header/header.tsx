import { Button } from "../Button/button";
import "./header.css";

interface HeaderProps {
  title?: string;
  onAction?: () => void;
  actionLabel?: string;
}

export function Header({
  title = "CultureOS",
  onAction,
  actionLabel = "Criar objetivo",
}: HeaderProps) {
  return (
    <header className="header">
      <div className="header__content">
        <div className="header__brand">
          <span className="header__logo">Culture</span>
          <span className="header__logo-accent">OS</span>
        </div>

        {title !== "CultureOS" && (
          <span className="header__title">
            {title}
          </span>
        )}

        <div className="header__actions">
          {onAction && (
            <Button
              variant="primary"
              onClick={onAction}
            >
              {actionLabel}
            </Button>
          )}
        </div>
      </div>
    </header>
  );
}