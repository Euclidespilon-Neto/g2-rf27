import { useEffect, useState } from "react";

import { getCurrentUser } from "./api/auth";
import { ApiError } from "./api/client";
import { sessionErrorMessage } from "./auth/errorMessages";
import { useAuth } from "./auth/useAuth";
import { Button } from "./components/Button/button";
import { Footer } from "./components/Footer/footer";
import { Header } from "./components/Header/header";
import { Topbar, type Theme } from "./components/Topbar/Topbar";
import { Text } from "./components/Text/text";
import { HomePage } from "./pages/HomePage";
import { Login } from "./pages/Login/Login";
import { ForgotPassword, ResetPassword } from "./pages/Login/PasswordRecovery";
import { redirectTo } from "./routing/navigation";
import { pageTitle as getPageTitle } from "./routing/pageTitle";
import { applyPalette, storedPalette } from "./theme/palettes";
import "./App.css";
import { EmployeeCreatePage } from "./pages/EmployeeCreatePage";
import { EmployeesPage } from "./pages/EmployeesPage";
import { GoalsPage } from "./pages/GoalsPage";
import { AssessmentsPage } from "./pages/AssessmentsPage";
import { NineBoxPage } from "./pages/NineBoxPage";
import { RoutinesPage } from "./pages/RoutinesPage";
import { PermissionsPage } from "./pages/PermissionsPage";
import { AreasPage } from "./pages/AreasPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { AttendancePage } from "./pages/AttendancePage";
import { OrgChartPage } from "./pages/OrgChartPage";
import { ReportsPage } from "./pages/ReportsPage";

function App() {
  const { isAuthenticated, signOut } = useAuth();
  const currentPath = window.location.pathname;
  const isLoginRoute = currentPath === "/login";
  const isForgotPasswordRoute = currentPath === "/esqueci-senha";
  const isResetPasswordRoute = currentPath === "/redefinir-senha";
  const isRecoveryRoute = isForgotPasswordRoute || isResetPasswordRoute;
  const isEmployeesRoute = currentPath === "/employees";
  const isEmployeeCreateRoute = currentPath === "/employees/new";
  const isGoalsRoute = currentPath === "/goals";
  const isAssessmentsRoute = currentPath === "/assessments";
  const isNineBoxRoute = currentPath === "/nine-box";
  const isRoutinesRoute = currentPath === "/rotinas";
  const isPermissionsRoute = currentPath === "/permissoes";
  const isAreasRoute = currentPath === "/areas";
  const isDocumentsRoute = currentPath === "/documentos";
  const isOrgChartRoute = currentPath === "/organograma";
<<<<<<< HEAD
  const isAttendanceRoute = currentPath === "/presenca";
=======
  const isReportsRoute = currentPath === "/relatorios";
>>>>>>> 26b2011 (FEAT: Relatórios e exportações)
  const [sessionState, setSessionState] = useState<
    | { status: "idle" | "checking" }
    | { status: "valid"; user: { user_id: string; email: string; role?: string } }
    | { status: "error"; message: string }
  >(() =>
    isAuthenticated && !isLoginRoute
      ? { status: "checking" }
      : { status: "idle" },
  );
  const [sessionCheckAttempt, setSessionCheckAttempt] = useState(0);
  const [theme, setTheme] = useState<Theme>(() =>
    window.localStorage.getItem("culture-os-theme") === "dark" ? "dark" : "light",
  );
  const [palette, setPalette] = useState(storedPalette);

  useEffect(() => {
    document.title = getPageTitle(isAuthenticated || isRecoveryRoute ? currentPath : "/login");
  }, [currentPath, isAuthenticated, isRecoveryRoute]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("culture-os-theme", theme);
  }, [theme]);

  useEffect(() => {
    applyPalette(palette);
  }, [palette]);

  useEffect(() => {
    if (!isAuthenticated && !isLoginRoute && !isRecoveryRoute) redirectTo("/login");
    else if (isAuthenticated && isLoginRoute) redirectTo("/");
  }, [isAuthenticated, isLoginRoute, isRecoveryRoute]);

  useEffect(() => {
    if (!isAuthenticated || isLoginRoute || isRecoveryRoute) {
      return;
    }

    let isActive = true;
    void getCurrentUser()
      .then((response) => {
        if (isActive) {
          setSessionState({ status: "valid", user: response.user });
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
  }, [isAuthenticated, isLoginRoute, isRecoveryRoute, sessionCheckAttempt]);

  if (isForgotPasswordRoute) {
    return <ForgotPassword />;
  }

  if (isResetPasswordRoute) {
    return <ResetPassword />;
  }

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
  const page = isEmployeesRoute ? (
    <EmployeesPage />
  ) : isEmployeeCreateRoute ? (
    <EmployeeCreatePage />
  ) : isGoalsRoute ? (
    <GoalsPage />
  ) : isAssessmentsRoute ? (
    <AssessmentsPage />
  ) : isNineBoxRoute ? (
    <NineBoxPage />
  ) : isRoutinesRoute ? (
    <RoutinesPage />
  ) : isPermissionsRoute ? (
    <PermissionsPage />
  ) : isAreasRoute ? (
    <AreasPage />
  ) : isDocumentsRoute ? (
    <DocumentsPage />
  ) : isOrgChartRoute ? (
    <OrgChartPage />
<<<<<<< HEAD
  ) : isAttendanceRoute ? (
    <AttendancePage />
=======
  ) : isReportsRoute ? (
    <ReportsPage />
>>>>>>> 26b2011 (FEAT: Relatórios e exportações)
  ) : (
    <HomePage />
  );

  return (
    <div className="app-layout">
      {sessionState.status === "valid" && (
        <Topbar currentPath={currentPath} user={sessionState.user} theme={theme} onSignOut={signOut}
          palette={palette} onChangePalette={setPalette}
          onToggleTheme={() => setTheme((current) => current === "light" ? "dark" : "light")} />
      )}
      <div className="app-layout__page">{page}</div>
      <Footer />
    </div>
  );
}

export default App;

