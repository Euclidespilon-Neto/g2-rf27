import { useState } from "react";

import { authenticate } from "../../api/auth";
import { loginErrorMessage } from "../../auth/errorMessages";
import { useAuth } from "../../auth/useAuth";
import { Button } from "../../components/Button/button";
import { Icon } from "../../components/Icon";
import { Eye, EyeOff, Lock, Mail } from "lucide-react";
import { LoginPresentation } from "./LoginPresentation";
import { Text } from "../../components/Text/text";
import { redirectTo } from "../../routing/navigation";
import "./Login.css";
import "./LoginLayout.css";

const REPOSITORY_URL = "https://github.com/BitStudioLabs/culture-os";

export function Login() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const missingFields: string[] = [];
    if (!email.trim()) {
      missingFields.push("e-mail");
    }
    if (!password) {
      missingFields.push("senha");
    }
    if (missingFields.length > 0) {
      setError(`Preencha ${missingFields.join(" e ")} para entrar.`);
      return;
    }

    const emailInput = event.currentTarget.elements.namedItem("email");
    if (emailInput instanceof HTMLInputElement && !emailInput.checkValidity()) {
      setError("Informe um endereço de e-mail válido.");
      return;
    }

    setError("");
    setIsSubmitting(true);

    try {
      const response = await authenticate(email.trim(), password);
      signIn(response);
      redirectTo("/");
    } catch (caughtError) {
      setError(loginErrorMessage(caughtError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="login-entry">
      <LoginPresentation />
      <div className="login-entry__content">
        <main className="login-entry__main">
          <div className="login-entry__panel">
            <div className="login-card__intro">
            <Text variant="title">Entrar na sua conta</Text>
            <Text variant="secondary">
              Acesse o CultureOS para gerenciar pessoas, metas e resultados da sua equipe.
            </Text>
          </div>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            <fieldset className="login-form__fieldset" disabled={isSubmitting}>
              <div className="login-form__field">
                <label className="login-form__label" htmlFor="login-email">
                  E-mail
                </label>
                <div className="login-entry__input">
                  <Mail className="login-entry__icon" aria-hidden="true" size={18} />
                  <input
                    placeholder="Seu e-mail"
                    autoComplete="username"
                    className="login-form__input"
                    id="login-email"
                    name="email"
                    onChange={(event) => setEmail(event.target.value)}
                    required
                    type="email"
                    value={email}
                    aria-describedby={error ? "login-error" : undefined}
                    aria-invalid={Boolean(error)}
                  />
                </div>
              </div>

              <div className="login-form__field">
                <label className="login-form__label" htmlFor="login-password">
                  Senha
                </label>
                <div className="login-entry__input">
                  <Lock className="login-entry__icon" aria-hidden="true" size={18} />
                  <input
                    placeholder="Sua senha"
                    autoComplete="current-password"
                    className="login-form__input"
                    id="login-password"
                    name="password"
                    onChange={(event) => setPassword(event.target.value)}
                    required
                    type={isPasswordVisible ? "text" : "password"}
                    value={password}
                    aria-describedby={error ? "login-error" : undefined}
                    aria-invalid={Boolean(error)}
                  />
                  <button
                    aria-label={isPasswordVisible ? "Ocultar senha" : "Mostrar senha"}
                    className="login-form__visibility"
                    onClick={() => setIsPasswordVisible((visible) => !visible)}
                    type="button"
                  >
                    {isPasswordVisible ? <EyeOff aria-hidden="true" size={18} /> : <Eye aria-hidden="true" size={18} />}
                  </button>
                </div>
              </div>

              <div className="login-form__options">
                <a className="login-form__forgot" href="/esqueci-senha">
                  Esqueceu sua senha?
                </a>
              </div>

            </fieldset>

            {error && (
              <p className="login-form__error" id="login-error" role="alert">
                {error}
              </p>
            )}

            <Button
              className="login-form__submit"
              disabled={isSubmitting}
              type="submit"
              aria-busy={isSubmitting}
            >
              {isSubmitting && (
                <span className="login-form__spinner" aria-hidden="true" />
              )}
              {isSubmitting ? "Entrando..." : "Entrar"}
            </Button>
            </form>
          </div>
        </main>

        <footer className="login-entry__footer">
          <div className="login-entry__footer-top">
            <p className="login-entry__footer-brand">
              <span>Culture<strong>OS</strong></span>{" "}
              <span className="login-entry__footer-sep" aria-hidden="true">·</span>{" "}
              <span>Pessoas, cultura e evolução</span>
            </p>
            <a
              className="login-entry__footer-social"
              href={REPOSITORY_URL}
              target="_blank"
              rel="noreferrer"
              aria-label="Repositório do Culture OS no GitHub"
            >
              <Icon name="github" size={18} />
            </a>
          </div>
          <div className="login-entry__footer-meta">
            <p>
              <Icon name="book" size={14} className="login-entry__footer-icon" />
              <span>
                Projeto da disciplina de Desenvolvimento de Sistemas
                <br />
                Ulbra Palmas · 2026/2
              </span>
            </p>
            <p>
              <Icon name="people" size={14} className="login-entry__footer-icon" />
              <span>Desenvolvido pela BitStudioLabs · © {new Date().getFullYear()} Culture OS</span>
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
}
