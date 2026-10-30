import { useState } from "react";

import { authenticate } from "../../api/auth";
import { loginErrorMessage } from "../../auth/errorMessages";
import { useAuth } from "../../auth/useAuth";
import { Button } from "../../components/Button/button";
import { Card } from "../../components/Card/card";
import { Footer } from "../../components/Footer/footer";
import { Header } from "../../components/Header/header";
import { Text } from "../../components/Text/text";
import { redirectTo } from "../../routing/navigation";
import "./Login.css";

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
    <div className="login-page">
      <Header />

      <main className="login-page__main">
        <Card className="login-card">
          <div className="login-card__intro">
            <Text variant="title">Entrar na sua conta</Text>
            <Text variant="secondary">
              Informe seu e-mail e sua senha para acessar o CultureOS.
            </Text>
          </div>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            <fieldset className="login-form__fieldset" disabled={isSubmitting}>
              <div className="login-form__field">
                <label className="login-form__label" htmlFor="login-email">
                  E-mail
                </label>
                <input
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

              <div className="login-form__field">
                <label className="login-form__label" htmlFor="login-password">
                  Senha
                </label>
                <div className="login-form__password">
                  <input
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
                    {isPasswordVisible ? "Ocultar" : "Mostrar"}
                  </button>
                </div>
              </div>

              <div className="login-form__options">
                <Text variant="secondary" className="login-form__forgot">
                  Esqueci minha senha
                </Text>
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
        </Card>
      </main>

      <Footer />
    </div>
  );
}
