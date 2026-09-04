import type { ReactNode } from "react";
import "./footer.css";

interface FooterProps {
  children?: ReactNode;
}

export function Footer({ children }: FooterProps) {
  return (
    <footer className="footer">
      <div className="footer__content">
        {children ?? (
          <span>
            © {new Date().getFullYear()} CultureOS
          </span>
        )}
      </div>
    </footer>
  );
}