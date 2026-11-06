
import { useEffect, useState } from "react";
import { loadEvaluationSummary } from "../api/assessments";
import { apiRequest, ApiError } from "../api/client";
import { useAuth } from "../auth/useAuth";
import { Button, Card, Text } from "../components";
import { Icon, type IconName } from "../components/Icon";
import "./HomePage.css";
import { getCurrentUser } from "../api/auth";
import { useCurrentUser } from "../hooks/useCurrentUser";
import { firstNameFrom, formatLongDate, greetingFor } from "./greeting";

const QUICK_ACTIONS: { href: string; icon: IconName; title: string; description: string }[] = [
  { href: "/employees", icon: "people", title: "Colaboradores", description: "Consultar e cadastrar pessoas" },
  { href: "/goals", icon: "target", title: "Metas e OKRs", description: "Cadastrar metas e acompanhar entregas técnicas" },
  { href: "/assessments", icon: "assessment", title: "Avaliação 360°", description: "Responder avaliações e acompanhar resultados" },
  { href: "/nine-box", icon: "grid", title: "9-Box", description: "Cruzar desempenho e potencial" },
  { href: "/procedimentos", icon: "file-text", title: "Procedimentos internos", description: "Criar e consultar procedimentos da empresa" },
];

interface Employee {
  id: string;
  full_name: string;
  email: string;
  department?: string | null;
  position?: string | null;
  is_active: boolean;
  created_at: string;
}

interface P2Performance {
  employee_id: string;
  pillar: string;
  name: string;
  planned: number;
  delivered: number;
  percentage: number | null;
  goals_count: number;
}

interface P1Attendance {
  employee_id: string;
  pillar: string;
  name: string;
  start_date: string;
  end_date: string;
  planned_hours: number;
  absence_hours: number;
  justified_absence_hours: number;
  unjustified_absence_hours: number;
  lateness_hours: number;
  absenteeism_percentage: number;
  occurrences_count: number;
}

const pillars = [
  {
    number: "01",
    title: "Presença e disciplina",
    href: null,
    linkLabel: "Módulo em breve",
    description: "Acompanhe os indicadores de presença e absenteísmo.",
    color: "primary",
  },
  {
    number: "02",
    title: "Entregas técnicas",
    href: "/goals",
    linkLabel: "Abrir Metas e OKRs",
    description: "Conecte metas, objetivos e resultados realizados.",
    color: "success",
  },
  {
    number: "03",
    title: "Comportamento e relacionamento",
    href: "/assessments",
    linkLabel: "Abrir Avaliação 360°",
    description: "Acompanhe avaliações e feedbacks de forma estruturada.",
    color: "vision",
  },
  {
    number: "04",
    title: "Potencial e direcionamento",
    href: "/nine-box",
    linkLabel: "Abrir 9-Box",
    description: "Organize o desenvolvimento e a evolução profissional.",
    color: "default",
  },
] as const;

export function HomePage() {
  const { signOut } = useAuth();
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loadingPeople, setLoadingPeople] = useState(true);
  const [peopleError, setPeopleError] = useState("");
  const [evaluationSummary, setEvaluationSummary] = useState({
    total: 0,
    completed: 0,
    positioned: 0,
  });

  const [p2, setP2] = useState<P2Performance | null>(null);
  const [loadingP2, setLoadingP2] = useState(true);
  const [p2Error, setP2Error] = useState("");
  const [p1, setP1] = useState<P1Attendance | null>(null);
  const [loadingP1, setLoadingP1] = useState(true);
  const [p1Error, setP1Error] = useState("");

  useEffect(() => {
    let active = true;

    apiRequest<Employee[]>(
      "/people/",
      {},
      { authenticated: true },
    )
      .then((data) => {
        if (active) {
          setEmployees(data);
          setPeopleError("");
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setPeopleError(
            error instanceof ApiError
              ? error.message
              : "Não foi possível carregar os colaboradores.",
          );
        }
      })
      .finally(() => {
        if (active) setLoadingPeople(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
  let active = true;

  async function loadP2() {
    try {
      setLoadingP2(true);
      setP2Error("");

      const currentUser = await getCurrentUser();
      const employeeId = currentUser.user.user_id;

      const result = await apiRequest<P2Performance>(
        `/performance/p2/${encodeURIComponent(employeeId)}`,
        {},
        { authenticated: true },
      );

      if (active) {
        setP2(result);
      }
    } catch (error: unknown) {
      if (active) {
        setP2(null);
        setP2Error(
          error instanceof ApiError
            ? error.message
            : "Não foi possível carregar o indicador P2.",
        );
      }
    } finally {
      if (active) {
        setLoadingP2(false);
      }
    }
  }

  void loadP2();

  return () => {
    active = false;
  };
}, []);

useEffect(() => {
  let active = true;

  async function loadP1() {
    try {
      setLoadingP1(true);
      setP1Error("");

      const currentUser = await getCurrentUser();
      const employeeId = currentUser.user.user_id;

      // Datas locais, para evitar diferenças de fuso horário.
      const now = new Date();
      const year = now.getFullYear();
      const month = now.getMonth();

      const startDate = [
        year,
        String(month + 1).padStart(2, "0"),
        "01",
      ].join("-");

      const lastDay = new Date(year, month + 1, 0).getDate();
      const endDate = [
        year,
        String(month + 1).padStart(2, "0"),
        String(lastDay).padStart(2, "0"),
      ].join("-");

      const result = await apiRequest<P1Attendance>(
        `/attendance/p1/${encodeURIComponent(employeeId)}?start_date=${startDate}&end_date=${endDate}`,
        {},
        { authenticated: true },
      );

      if (active) {
        setP1(result);
      }
    } catch (error: unknown) {
      if (active) {
        setP1(null);
        setP1Error(
          error instanceof ApiError
            ? error.message
            : "Não foi possível carregar o indicador P1.",
        );
      }
    } finally {
      if (active) {
        setLoadingP1(false);
      }
    }
  }

  void loadP1();

  return () => {
    active = false;
  };
}, []);


  const currentUser = useCurrentUser();
  const currentEmployee = currentUser
    ? employees.find((employee) => employee.id === currentUser.id)
    : undefined;
  const firstName = firstNameFrom(currentEmployee?.full_name, currentUser?.email);
  const today = new Date();
  const greeting = firstName
    ? `${greetingFor(today)}, ${firstName}!`
    : `${greetingFor(today)}!`;

  const activeEmployees = employees.filter(
    (employee) => employee.is_active,
  ).length;

  const formatPercent = (value: number) =>
    `${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;

  const pillarIndicators: Record<string, string> = {
    "01": p1 ? `${formatPercent(p1.absenteeism_percentage)} de absenteísmo no mês` : "Sem dados no mês",
    "02":
      p2?.percentage != null
        ? `${formatPercent(p2.percentage)} das entregas realizadas`
        : "Sem metas com entregas",
    "03":
      evaluationSummary.total > 0
        ? `${evaluationSummary.completed} de ${evaluationSummary.total} avaliações concluídas`
        : "Nenhuma avaliação aberta",
    "04": `${evaluationSummary.positioned} colaboradores no 9-Box`,
  };

 

  useEffect(() => {
    let isActive = true;

    loadEvaluationSummary()
      .then((summary) => {
        if (isActive) {
          setEvaluationSummary(summary);
        }
      })
      .catch(() => undefined);

    return () => {
      isActive = false;
    };
  }, []);

  return (
    <div className="app home">

      <main className="home__main">
        {peopleError && (
          <div className="home__error" role="alert">
            <span>{peopleError}</span>
            <Button
              variant="outline"
              onClick={() => window.location.reload()}
            >
              Tentar novamente
            </Button>
          </div>
        )}

        <section className="home__welcome" aria-labelledby="welcome-title">
          <Card variant="primary" className="home__welcome-card">
            <div className="home__welcome-copy">
              <Text variant="label">{formatLongDate(today)}</Text>
              <Text variant="title" id="welcome-title">
                {greeting}
              </Text>
              <Text variant="secondary">Cultura forte. Pessoas no centro.</Text>
            </div>

            <div className="home__welcome-symbol" aria-hidden="true">
              <span>c</span>
              <span>o</span>
              <span>s</span>
            </div>
          </Card>
        </section>

        <section className="home__metrics" aria-label="Resumo da organização">
          <Card variant="default" className="home__metric">
            <div className="home__metric-head">
              <span className="home__metric-icon home__metric-icon--primary">
                <Icon name="people" />
              </span>
              <Text variant="secondary">Colaboradores ativos</Text>
            </div>
            <strong className="home__metric-value">
              {loadingPeople ? "—" : peopleError ? "—" : activeEmployees}
            </strong>
            <span className="home__metric-foot">
              {peopleError
                ? "Não foi possível consultar a API"
                : "Conforme cadastro de pessoas"}
            </span>
          </Card>

          
<Card variant="default" className="home__metric">
  <div className="home__metric-head">
    <span className="home__metric-icon home__metric-icon--primary">
      <Icon name="clock" />
    </span>
    <Text variant="secondary">Presença e Disciplina</Text>
  </div>

  <strong className="home__metric-value">
    {loadingP1
      ? "—"
      : p1Error
        ? "—"
        : p1
          ? `${p1.absenteeism_percentage.toLocaleString("pt-BR", {
              maximumFractionDigits: 2,
            })}%`
          : "—"}
  </strong>

  <span className="home__metric-foot">
    {loadingP1
      ? "Carregando absenteísmo..."
      : p1Error
        ? p1Error
        : p1
          ? `${p1.absence_hours.toLocaleString("pt-BR")} h de ausência no mês`
          : "Sem dados disponíveis"}
  </span>
</Card>


          <Card variant="default" className="home__metric">
  <div className="home__metric-head">
    <span className="home__metric-icon home__metric-icon--success">
      <Icon name="target" />
    </span>
    <Text variant="secondary">Metas e OKRs</Text>
  </div>

  <strong className="home__metric-value">
    {loadingP2
      ? "—"
      : p2Error
        ? "—"
        : p2?.percentage == null
          ? "—"
          : `${p2.percentage.toLocaleString("pt-BR", {
              maximumFractionDigits: 2,
            })}%`}
  </strong>

  <span className="home__metric-foot">
    {loadingP2
      ? "Carregando entregas técnicas..."
      : p2Error
        ? p2Error
        : p2?.goals_count === 0
          ? "Sem metas cadastradas"
          : p2?.percentage == null
            ? "Sem dados suficientes para calcular"
            : `${p2.delivered.toLocaleString("pt-BR")} de ${p2.planned.toLocaleString("pt-BR")} planejados`}
  </span>
</Card>

          <Card variant="default" className="home__metric">
            <div className="home__metric-head">
              <span className="home__metric-icon home__metric-icon--vision">
                <Icon name="assessment" />
              </span>
              <Text variant="secondary">Avaliações 360°</Text>
            </div>
            <strong className="home__metric-value">
              {evaluationSummary.completed}
            </strong>
            <span className="home__metric-foot">
              {evaluationSummary.total === 0
                ? "Nenhuma avaliação aberta"
                : `${evaluationSummary.completed} de ${evaluationSummary.total} concluídas`}
            </span>
          </Card>

          <Card variant="default" className="home__metric">
            <div className="home__metric-head">
              <span className="home__metric-icon home__metric-icon--neutral">
                <Icon name="grid" />
              </span>
              <Text variant="secondary">Resultados 9-Box</Text>
            </div>
            <strong className="home__metric-value">
              {evaluationSummary.positioned}
            </strong>
            <span className="home__metric-foot">
              Colaboradores posicionados
            </span>
          </Card>
        </section>

        
<section className="home__quick-actions" aria-labelledby="quick-actions-title">
  <div className="home__section-heading">
    <div>
      <Text variant="subtitle" id="quick-actions-title">
        Ações rápidas
      </Text>
      <Text variant="secondary">
        Acesse os principais fluxos de gestão de pessoas.
      </Text>
    </div>
  </div>

  <div className="home__quick-grid">
    {QUICK_ACTIONS.map((action) => (
      <a key={action.href} className="home__quick-action" href={action.href}>
        <span className="home__quick-action-head">
          <span className="home__quick-action-icon"><Icon name={action.icon} /></span>
          <Icon name="arrow-up-right" size={18} className="home__quick-action-arrow" />
        </span>
        <strong>{action.title}</strong>
        <small>{action.description}</small>
      </a>
    ))}
  </div>
</section>


        <section className="home__pillars" id="home-pillars">
          <div className="home__section-heading">
            <div>
              <Text variant="subtitle">Os quatro pilares</Text>
              <Text variant="secondary">
                Uma visão integrada de pessoas, entregas e desenvolvimento.
              </Text>
            </div>
            <span className="home__section-tag">CULTURE OS</span>
          </div>

          <div className="home__grid">
            {pillars.map((pillar) => (
              <Card
                key={pillar.number}
                variant={pillar.color}
                className="home__pillar-card"
              >
                <div className="home__pillar-top">
                  <Text variant="caption">PILAR {pillar.number}</Text>
                  <span>{pillar.number}</span>
                </div>
                <Text variant="subtitle">{pillar.title}</Text>
                <Text variant="secondary">{pillar.description}</Text>
                <span className="home__pillar-indicator">
                  {pillarIndicators[pillar.number]}
                </span>
                {pillar.href ? (
                  <a className="home__pillar-link" href={pillar.href}>
                    {pillar.linkLabel} <span aria-hidden="true">→</span>
                  </a>
                ) : (
                  <span className="home__pillar-link home__pillar-link--disabled">
                    {pillar.linkLabel}
                  </span>
                )}
              </Card>
            ))}
          </div>
        </section>

        <section className="home__lower-grid">
          <Card variant="default" className="home__empty-panel">
            <div className="home__panel-heading">
              <div>
                <Text variant="subtitle">Atividade recente</Text>
                <Text variant="secondary">
                  Reconhecimentos e acontecimentos da equipe.
                </Text>
              </div>
              <Icon name="arrow-up-right" />
            </div>
            <div className="home__empty-state">
              <span className="home__empty-icon"><Icon name="activity" /></span>
              <strong>Nenhuma atividade disponível</strong>
              <span>
                As atividades aparecerão aqui quando houver dados
                disponíveis no sistema.
              </span>
            </div>
          </Card>

          <Card variant="default" className="home__empty-panel">
            <div className="home__panel-heading">
              <div>
                <Text variant="subtitle">Insights do Culture OS</Text>
                <Text variant="secondary">
                  Apoio à análise e ao desenvolvimento das equipes.
                </Text>
              </div>
              <Icon name="sparkles" />
            </div>
            <div className="home__empty-state">
              <span className="home__empty-icon"><Icon name="sparkles" /></span>
              <strong>Aguardando dados</strong>
              <span>
                Não há insights calculados para exibir neste momento.
              </span>
            </div>
          </Card>
        </section>

        <section className="home__outlook">
          <Card variant="default" className="home__outlook-card">
            <div>
              <Text variant="label">PRÓXIMOS PASSOS</Text>
              <Text variant="subtitle">
                Construa uma cultura que evolui com as pessoas
              </Text>
              <Text variant="secondary">
                Cadastros, avaliações e indicadores serão apresentados
                conforme as funcionalidades forem disponibilizadas.
              </Text>
            </div>
            <Button variant="outline" onClick={signOut}>
              Encerrar sessão
            </Button>
          </Card>
        </section>
      </main>

    </div>
  );
}

