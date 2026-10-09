import { useEffect, useState } from "react";

import { getCurrentUser } from "./api/auth";
import { ApiError } from "./api/client";
import { useAuth } from "./auth/useAuth";
import { Button } from "./components/Button/button";
import { Footer } from "./components/Footer/footer";
import { Header } from "./components/Header/header";
import { Text } from "./components/Text/text";
import { HomePage } from "./pages/HomePage";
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

  return <HomePage />;
}

export default App;
