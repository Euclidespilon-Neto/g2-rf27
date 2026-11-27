import { Check } from "lucide-react";

const HIGHLIGHTS = ["Metas e OKRs", "Avaliações 360°", "Gestão de desempenho"];

function BrandMark() {
  return (
    <svg className="login-presentation__mark" viewBox="14 14 40 36" aria-hidden="true" focusable="false">
      <path d="M40.5 23.5a13 13 0 1 0 0 17" fill="none" stroke="currentColor" strokeWidth="7" strokeLinecap="round" />
      <circle cx="45" cy="32" r="5" fill="#7ce3b5" />
    </svg>
  );
}

export function LoginPresentation() {
  return (
    <aside className="login-presentation" aria-label="Sobre o CultureOS">
      <svg className="login-presentation__waves" viewBox="0 0 600 800" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <path d="M260 0C340 90 470 120 600 95V0Z" fill="#2f7a63" opacity=".55" />
        <path d="M0 640C140 590 300 600 420 660C500 700 560 740 600 730V800H0Z" fill="#145d4c" opacity=".7" />
        <path d="M120 800C230 720 380 700 600 690V800Z" fill="#3d8872" opacity=".5" />
      </svg>

      <div className="login-presentation__inner">
        <div className="login-presentation__brand">
          <BrandMark />
          <span>Culture<strong>OS</strong></span>
        </div>
        <p className="login-presentation__headline">
          Gestão de pessoas, performance e cultura em um só lugar.
        </p>
        <ul className="login-presentation__list" aria-label="Recursos do CultureOS">
          {HIGHLIGHTS.map((item) => (
            <li key={item}>
              <span className="login-presentation__check"><Check size={14} strokeWidth={3} aria-hidden="true" /></span>
              {item}
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
