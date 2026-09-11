import { Button } from "./components/Button/button";
import { Card } from "./components/Card/card";
import { Footer } from "./components/Footer/footer";
import { Header } from "./components/Header/header";
import { Text } from "./components/Text/text";
import "./App.css";

function App() {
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