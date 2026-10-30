import { Button } from "../Button/button";
import { UserMenu, type UserMenuProps } from "../UserMenu/UserMenu";
import "./header.css";

interface HeaderProps {
  title?: string;
  onAction?: () => void;
  actionLabel?: string;
  user?: UserMenuProps;
}

export function Header({
  title = "CultureOS",
  onAction,
  actionLabel = "Criar objetivo",
  user,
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

        {user && <UserMenu {...user} />}
      </div>
    </header>
  );
}