import { useState } from "react";

import { confirmPasswordReset, requestPasswordReset } from "../../api/auth";
import { ApiError } from "../../api/client";
import { Button } from "../../components/Button/button";
import { Card } from "../../components/Card/card";
import { Footer } from "../../components/Footer/footer";
import { Header } from "../../components/Header/header";
import { Text } from "../../components/Text/text";
import "./Login.css";

const REQUEST_MESSAGE = "Se o e-mail estiver cadastrado, você receberá um link para redefinir sua senha.";

function RecoveryLayout({ title, description, children }: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div className="login-page">
      <Header />
      <main className="login-page__main">
        <Card className="login-card">
          <div className="login-card__intro">
            <Text variant="title">{title}</Text>
            <Text variant="secondary">{description}</Text>
          </div>
          {children}
        </Card>
      </main>
      <Footer />
    </div>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem("email");
    if (!(input instanceof HTMLInputElement) || !input.checkValidity()) {
      setError("Informe um endereço de e-mail válido.");
      return;
    }
    setError("");
    setIsSubmitting(true);
    try {
      await requestPasswordReset(email.trim());
      setSent(true);
    } catch {
      setError("Não foi possível enviar o pedido. Tente novamente em instantes.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <RecoveryLayout title="Recuperar senha" description="Informe seu e-mail para receber um link de redefinição.">
      {sent ? (
        <div className="login-form" role="status">
          <p className="login-form__notice">{REQUEST_MESSAGE}</p>
          <a className="login-form__back" href="/login">Voltar para o login</a>
        </div>
      ) : (
        <form className="login-form" onSubmit={submit} noValidate>
          <div className="login-form__field">
            <label className="login-form__label" htmlFor="recovery-email">E-mail</label>
            <input
              autoComplete="email"
              className="login-form__input"
              id="recovery-email"
              name="email"
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={isSubmitting}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "recovery-error" : undefined}
            />
          </div>
          {error && <p className="login-form__error" id="recovery-error" role="alert">{error}</p>}
          <Button className="login-form__submit" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Enviando..." : "Enviar link"}
          </Button>
          <a className="login-form__back" href="/login">Voltar para o login</a>
        </form>
      )}
    </RecoveryLayout>
  );
}

export function ResetPassword() {
  const token = new URLSearchParams(window.location.search).get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (password.length < 6 || new TextEncoder().encode(password).length > 72) {
      setError("A senha deve ter pelo menos 6 caracteres e no máximo 72 bytes.");
      return;
    }
    if (password !== confirmation) {
      setError("As senhas não conferem.");
      return;
    }
    setError("");
    setIsSubmitting(true);
    try {
      await confirmPasswordReset(token, password, confirmation);
      window.history.replaceState(null, "", "/redefinir-senha");
      setDone(true);
    } catch (caughtError) {
      setError(caughtError instanceof ApiError && caughtError.status === 400
        ? "Este link é inválido ou venceu. Peça um novo link."
        : "Não foi possível alterar a senha. Tente novamente em instantes.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <RecoveryLayout title="Redefinir senha" description="Escolha uma nova senha para sua conta.">
      {done ? (
        <div className="login-form" role="status">
          <p className="login-form__notice">Senha alterada. Entre com sua nova senha.</p>
          <a className="login-form__back" href="/login">Ir para o login</a>
        </div>
      ) : !token ? (
        <div className="login-form">
          <p className="login-form__error" role="alert">Este link é inválido. Peça um novo link.</p>
          <a className="login-form__back" href="/esqueci-senha">Pedir outro link</a>
        </div>
      ) : (
        <form className="login-form" onSubmit={submit} noValidate>
          <div className="login-form__field">
            <label className="login-form__label" htmlFor="new-password">Nova senha</label>
            <input className="login-form__input" id="new-password" type="password"
              autoComplete="new-password" minLength={6} required value={password}
              onChange={(event) => setPassword(event.target.value)} disabled={isSubmitting} />
          </div>
          <div className="login-form__field">
            <label className="login-form__label" htmlFor="confirm-password">Confirme a nova senha</label>
            <input className="login-form__input" id="confirm-password" type="password"
              autoComplete="new-password" minLength={6} required value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)} disabled={isSubmitting} />
          </div>
          {error && <p className="login-form__error" role="alert">{error}</p>}
          <Button className="login-form__submit" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Alterando..." : "Alterar senha"}
          </Button>
          <a className="login-form__back" href="/esqueci-senha">Pedir outro link</a>
        </form>
      )}
    </RecoveryLayout>
  );
}
