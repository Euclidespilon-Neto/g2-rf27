import { useEffect, useState } from "react";

import { getCurrentUser } from "./api/auth";
import { ApiError } from "./api/client";
import { useAuth } from "./auth/useAuth";
import { Button } from "./components/Button/button";
import { Card } from "./components/Card/card";
import { Footer } from "./components/Footer/footer";
import { Header } from "./components/Header/header";
import { Text } from "./components/Text/text";
import { Login } from "./pages/Login/Login";
import "./App.css";

function App() {
  const { isAuthenticated } = useAuth();
  const isLoginRoute = window.location.pathname === "/login";
  const [sessionState, setSessionState] = useState<
    | { status: "idle" | "checking" | "valid" }
    | { status: "error"; message: string }
  >(() =>
    isAuthenticated && !isLoginRoute
      ? { status: "checking" }
      : { status: "idle" },
  );
  const [sessionCheckAttempt, setSessionCheckAttempt] = useState(0);

  useEffect(() => {
    if (!isAuthenticated && !isLoginRoute) {
      window.location.replace("/login");
    } else if (isAuthenticated && isLoginRoute) {
      window.location.replace("/");
    } else if (isAuthenticated && window.location.pathname !== "/") {
      window.location.replace("/");
    }
  }, [isAuthenticated, isLoginRoute]);

  useEffect(() => {
    if (!isAuthenticated || isLoginRoute) {
      return;
    }

    let isActive = true;
    void getCurrentUser()
      .then(() => {
        if (isActive) {
          setSessionState({ status: "valid" });
        }
      })
      .catch((error: unknown) => {
        if (!isActive) {
          return;
        }

        if (error instanceof ApiError && error.status === 401) {
          return;
        }

        setSessionState({
          status: "error",
          message:
            error instanceof ApiError
              ? error.message
              : "Não foi possível verificar sua sessão. Tente novamente.",
        });
      });

    return () => {
      isActive = false;
    };
  }, [isAuthenticated, isLoginRoute, sessionCheckAttempt]);

  if (!isAuthenticated || isLoginRoute) {
    return <Login />;
  }

  if (sessionState.status === "checking" || sessionState.status === "error") {
    const isChecking = sessionState.status === "checking";

    return (
      <div className="app">
        <Header />
        <main className="app__main" aria-busy={isChecking}>
          {isChecking ? (
            <Text variant="secondary">Verificando sua sessão...</Text>
          ) : (
            <>
              <Text variant="subtitle">Não foi possível verificar sua sessão</Text>
              {sessionState.status === "error" && (
                <Text variant="secondary">{sessionState.message}</Text>
              )}
              <Button
                className="app__button"
                onClick={() => {
                  setSessionState({ status: "checking" });
                  setSessionCheckAttempt((attempt) => attempt + 1);
                }}
              >
                Tentar novamente
              </Button>
            </>
          )}
        </main>
        <Footer />
      </div>
    );
  }

  return (
    <div className="app">
      <Header
        title="Componentes"
        actionLabel="Ação do header"
        onAction={() => alert("Ação do Header funcionando")}
      />

      <main className="app__main">
        <section className="app__intro">
          <Text variant="title">Página de teste</Text>
          <Text variant="secondary">
            Uma visão rápida das variantes e propriedades dos componentes do CultureOS.
          </Text>
        </section>

        <section className="app__section" aria-labelledby="text-variants-title">
          <Text variant="subtitle" className="app__section-title" id="text-variants-title">
            Text
          </Text>
          <Card variant="default" className="text-showcase">
            <Text variant="title">Título principal</Text>
            <Text variant="subtitle">Subtítulo de apoio</Text>
            <Text variant="body">Texto de conteúdo para leitura.</Text>
            <Text variant="secondary">Texto secundário para informações auxiliares.</Text>
            <Text variant="caption">Legenda pequena</Text>
            <Text variant="label">Rótulo</Text>
          </Card>
        </section>

        <section className="app__section" aria-labelledby="card-variants-title">
          <Text variant="subtitle" className="app__section-title" id="card-variants-title">
            Card
          </Text>
          <div className="app__cards">
            <Card variant="default">
              <Text variant="subtitle">Default</Text>
              <Text variant="secondary">Card sem destaque de cor.</Text>
            </Card>
            <Card variant="primary">
              <Text variant="subtitle">Primary</Text>
              <Text variant="secondary">Card para ações principais.</Text>
            </Card>
            <Card variant="success">
              <Text variant="subtitle">Success</Text>
              <Text variant="secondary">Card para estados concluídos.</Text>
            </Card>
            <Card variant="vision">
              <Text variant="subtitle">Vision</Text>
              <Text variant="secondary">Card para visão e planejamento.</Text>
            </Card>
          </div>
        </section>

        <section className="app__section" aria-labelledby="button-variants-title">
          <Text variant="subtitle" className="app__section-title" id="button-variants-title">
            Button
          </Text>
          <Card>
            <div className="button-showcase">
              <Button onClick={() => alert("Primary funcionando")}>Primary</Button>
              <Button variant="success" onClick={() => alert("Success funcionando")}>Success</Button>
              <Button variant="secondary">Secondary</Button>
              <Button variant="vision">Vision</Button>
              <Button variant="outline">Outline</Button>
              <Button disabled>Disabled</Button>
            </div>
          </Card>
        </section>
      </main>

      <Footer>CultureOS - catálogo de componentes</Footer>
    </div>
  );
}

export default App;