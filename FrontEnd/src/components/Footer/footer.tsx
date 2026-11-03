import type { ReactNode } from "react";
import { Icon } from "../Icon";
import "./footer.css";

const REPOSITORY_URL = "https://github.com/BitStudioLabs/culture-os";

interface FooterProps {
  children?: ReactNode;
}

export function Footer({ children }: FooterProps) {
  return (
    <footer className="footer">
      <div className="footer__content">
        {children ?? (
          <>
            <div className="footer__info">
              <p className="footer__brand">Culture<strong>OS</strong> · Pessoas, cultura e evolução</p>
              <p className="footer__line">
                <Icon name="book" size={18} />
                <span>
                  Projeto da disciplina de Desenvolvimento de Sistemas
                  <br />
                  Ulbra Palmas · 2026/2
                </span>
              </p>
              <p className="footer__line">
                <Icon name="people" size={18} />
                <span>
                  Desenvolvido pela BitStudioLabs
                  <br />© {new Date().getFullYear()} Culture OS
                </span>
              </p>
            </div>
            <a className="footer__social" href={REPOSITORY_URL} target="_blank" rel="noreferrer"
              aria-label="Repositório do Culture OS no GitHub">
              <Icon name="github" size={28} />
            </a>
          </>
        )}
      </div>
    </footer>
  );
}
