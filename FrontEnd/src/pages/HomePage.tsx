import { useAuth } from "../auth/useAuth";
import { Card } from "../components/Card/card";
import { Footer } from "../components/Footer/footer";
import { Header } from "../components/Header/header";
import { Text } from "../components/Text/text";

export function HomePage() {
  const { signOut } = useAuth();

  return (
    <div className="app">
      <Header title="Home" actionLabel="Sair" onAction={signOut} />

      <main className="app__main">
        <section className="app__intro">
          <Text variant="title">Home</Text>
          <Text variant="secondary">Área protegida do CultureOS.</Text>
        </section>

        <section className="app__section" aria-labelledby="modules-title">
          <Text variant="subtitle" className="app__section-title" id="modules-title">
            Módulos
          </Text>
          <div className="app__grid">
            <Card variant="primary">
              <Text variant="subtitle">Avaliação 360°</Text>
              <Text variant="secondary">
                Funcionalidades de avaliação em desenvolvimento.
              </Text>
            </Card>
            <Card variant="vision">
              <Text variant="subtitle">Planejamento</Text>
              <Text variant="secondary">
                Novos módulos serão incorporados nas próximas histórias.
              </Text>
            </Card>
          </div>
        </section>
      </main>

      <Footer>CultureOS — Home protegida</Footer>
    </div>
  );
}
