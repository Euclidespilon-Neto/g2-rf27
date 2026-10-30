import { useEffect, useState } from "react";

import { getCurrentUser } from "./api/auth";
import { ApiError } from "./api/client";
import { sessionErrorMessage } from "./auth/errorMessages";
import { useAuth } from "./auth/useAuth";
import { Button } from "./components/Button/button";
import { Footer } from "./components/Footer/footer";
import { Header } from "./components/Header/header";
import { Sidebar } from "./components/Sidebar/Sidebar";
import { Text } from "./components/Text/text";
import { HomePage } from "./pages/HomePage";
import { Login } from "./pages/Login/Login";
import { redirectTo } from "./routing/navigation";
import { pageTitle } from "./routing/pageTitle";
import "./App.css";
import { EmployeeCreatePage } from "./pages/EmployeeCreatePage";
import { GoalsPage } from "./pages/GoalsPage";
import { AssessmentsPage } from "./pages/AssessmentsPage";
import { NineBoxPage } from "./pages/NineBoxPage";

function App() {
  const { isAuthenticated, signOut } = useAuth();
 const currentPath = window.location.pathname;
const isLoginRoute = currentPath === "/login";
const isEmployeeCreateRoute = currentPath === "/employees/new";
const isGoalsRoute = currentPath === "/goals";
const isAssessmentsRoute = currentPath === "/assessments";
const isNineBoxRoute = currentPath === "/nine-box";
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
    document.title = pageTitle(isAuthenticated ? currentPath : "/login");
  }, [currentPath, isAuthenticated]);

  useEffect(() => {
  if (!isAuthenticated && !isLoginRoute) {
    redirectTo("/login");
  } else if (isAuthenticated && isLoginRoute) {
    redirectTo("/");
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
          message: sessionErrorMessage(error),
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
  const page = isEmployeeCreateRoute ? (
    <EmployeeCreatePage />
  ) : isGoalsRoute ? (
    <GoalsPage />
  ) : isAssessmentsRoute ? (
    <AssessmentsPage />
  ) : isNineBoxRoute ? (
    <NineBoxPage />
  ) : (
    <HomePage />
  );

  return (
    <div className="app-layout">
      <Sidebar currentPath={currentPath} onSignOut={signOut} />
      <div className="app-layout__page">{page}</div>
    </div>
  );

}

export default App;
