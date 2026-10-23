import { useAuth } from "../auth/useAuth";
import { Button, Card, Footer, Header, Text } from "../components";
import "./HomePage.css";

const pillars = [
  {
    title: "Pessoas",
    description:
      "Acompanhe colaboradores, suas jornadas e as relações que fortalecem as equipes.",
    variant: "primary",
    number: "01",
  },
  {
    title: "Cultura",
    description:
      "Transforme valores e rituais em práticas presentes no dia a dia da organização.",
    variant: "vision",
    number: "02",
  },
  {
    title: "Performance",
    description:
      "Conecte objetivos, feedbacks e avaliações para acompanhar resultados.",
    variant: "success",
    number: "03",
  },
  {
    title: "Desenvolvimento",
    description:
      "Apoie o crescimento profissional com conversas e próximos passos claros.",
    variant: "default",
    number: "04",
  },
] as const;

export function HomePage() {
  const { signOut } = useAuth();

  return (
    <div className="app home">
      <Header title="Visão geral" actionLabel="Sair" onAction={signOut} />

      <main className="home__main">
        <section className="home__welcome" aria-labelledby="welcome-title">
          <Card variant="primary" className="home__welcome-card">
            <div className="home__welcome-copy">
              <Text variant="label">CULTURE OS · GESTÃO DE PESSOAS</Text>
              <Text variant="title" id="welcome-title">
                Cultura forte. Pessoas no centro.
              </Text>
              <Text variant="secondary">
                Um espaço para conectar cultura, desenvolvimento e resultados
                em uma jornada única para sua organização.
              </Text>
            </div>
            <Button
              onClick={() =>
                document.getElementById("home-pillars")?.scrollIntoView({
                  behavior: "smooth",
                })
              }
            >
              Conhecer os pilares
            </Button>
          </Card>
        </section>

        <section
          className="home__pillars"
          id="home-pillars"
          aria-labelledby="pillars-title"
        >
          <div className="home__section-heading">
            <div>
              <Text variant="subtitle" id="pillars-title">
                Uma visão integrada da sua organização
              </Text>
              <Text variant="secondary">
                Quatro pilares para transformar intenção em evolução contínua.
              </Text>
            </div>
            <Text variant="caption">CULTURE OS</Text>
          </div>

          <div className="home__grid">
            {pillars.map((pillar) => (
              <Card
                key={pillar.number}
                variant={pillar.variant}
                className="home__pillar-card"
              >
                <div className="home__pillar-top">
                  <Text variant="caption">PILAR {pillar.number}</Text>
                  <span aria-hidden="true">{pillar.number}</span>
                </div>
                <Text variant="subtitle">{pillar.title}</Text>
                <Text variant="secondary">{pillar.description}</Text>
              </Card>
            ))}
          </div>
        </section>

        <section className="home__outlook" aria-labelledby="outlook-title">
          <Card variant="default" className="home__outlook-card">
            <div>
              <Text variant="label">PRÓXIMO PASSO</Text>
              <Text variant="subtitle" id="outlook-title">
                Sua jornada começa pelas pessoas
              </Text>
              <Text variant="secondary">
                Explore os pilares e acompanhe as novas funcionalidades do
                Culture OS à medida que elas chegam à sua equipe.
              </Text>
            </div>
            <Button variant="outline" onClick={signOut}>
              Encerrar sessão
            </Button>
          </Card>
        </section>
      </main>

      <Footer>Culture OS · Pessoas, cultura e evolução</Footer>
    </div>
  );
}
