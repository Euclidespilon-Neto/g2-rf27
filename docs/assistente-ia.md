# Assistente de IA para gestores

Esboço do assistente do Culture OS. O gestor pergunta em linguagem natural sobre
a própria equipe ou sobre a documentação, e o assistente responde com base nos
dados do sistema. Antes de qualquer chamada à IA na nuvem, os nomes são trocados
por apelidos.

## Perguntas que o assistente atende

| Tipo | Exemplos |
|---|---|
| Uma pessoa | "Como está a Ana?" · "Por que o Bruno está como Enigma no 9-Box?" |
| A equipe | "Quem da minha equipe está com meta atrasada?" · "Quem ainda não aceitou as metas?" · "Quem teve mais faltas este mês?" |
| Política | "Como funciona o reembolso?" (usa a busca da documentação que já existe) |
| Mista | "O Pedro está com muitas faltas, o que a política diz?" |

O assistente **resume dados, não decide**. Ele não recomenda demissão, punição
ou promoção e não diz quem "merece" algo. Toda resposta sobre pessoas termina
lembrando que é apoio à conversa e não substitui a avaliação do gestor (LGPD,
art. 20: decisões automatizadas).

## Fluxo de uma pergunta

```mermaid
sequenceDiagram
  participant G as Gestor (painel)
  participant B as Backend (local)
  participant Q as Groq (nuvem)
  G->>B: "Como está a Ana?"
  B->>B: pessoas que o gestor pode ver (team_ids / nine_box.view)
  B->>B: troca "Ana" por PESSOA_1
  B->>Q: classificar "Como está a PESSOA_1?" (JSON schema)
  Q-->>B: {intencao: DESEMPENHO, pessoas: [PESSOA_1], escopo: individual}
  B->>B: busca indicadores com os services do sistema
  B->>Q: indicadores de PESSOA_1 + pergunta
  Q-->>B: resposta com PESSOA_1
  B->>B: troca PESSOA_1 de volta por "Ana"
  B-->>G: resposta + indicadores usados
```

1. **Permissão (local):** o conjunto de pessoas visíveis é a equipe abaixo do
   gestor no organograma (`team_ids`). Quem tem `nine_box.view` (RH, diretoria)
   vê a empresa inteira. A própria pessoa sempre pode perguntar sobre si.
2. **Nomes (local):** o backend procura na pergunta os nomes das pessoas
   visíveis e troca cada um por `PESSOA_1`, `PESSOA_2`...
   - Nome ambíguo (duas "Ana"): o assistente pergunta qual, sem chamar a IA.
   - Nome de alguém fora do conjunto visível: responde "você não tem acesso a
     essa pessoa", sem chamar a IA.
3. **Classificação (Groq, modelo pequeno):** recebe só a pergunta com apelidos e
   devolve, em JSON validado por schema, a intenção (`DESEMPENHO`, `POLITICA` ou
   `MISTA`), as pessoas citadas e o escopo (`individual` ou `equipe`).
4. **Dados (local):** o backend monta os indicadores com as funções que já
   existem. **A IA nunca escreve SQL** nem escolhe quais tabelas ler.
5. **Resposta (Groq, modelo grande):** recebe os indicadores com apelidos e
   escreve uma resposta curta, citando os números.
6. **Volta dos nomes (local):** os apelidos voltam a ser nomes antes de a
   resposta ir para a tela.

## O que vai e o que não vai para a IA

| Vai (minimizado, com apelido) | Fonte no código | Nunca vai |
|---|---|---|
| % de atingimento das metas, metas atrasadas, aceite pendente | `performance.service.calculate_p2`, `goals` | nome, e-mail, CPF, telefone |
| Eixo X, Eixo Y, quadrante do 9-Box, alerta de incongruência | `performance.service.calculate_nine_box` | data de nascimento |
| Nota da 360° por perspectiva, com a regra de anonimato (menos de 2 pares fica oculta) | `assessment_360.service.consolidate_perspectives` | comentários e respostas da 360° |
| Faltas injustificadas e absenteísmo do mês (P1) | `attendance.service` | quem avaliou quem |
| Ações do PDCA concluídas e pendentes | `assessment_360.pdca` | data de admissão exata (vai "N meses de casa") |
| Trechos da documentação publicada que a pessoa pode ver | `documents.service.search_documents` | dados de pessoas fora do conjunto visível |

Textos livres que vão para a IA (título de meta, ação do PDCA, trecho de
documento) passam pela mesma troca de nomes antes de sair.

## Groq

API compatível com a da OpenAI (`https://api.groq.com/openai/v1/chat/completions`),
chamada com `httpx`, que o backend já usa. Não precisa de biblioteca nova.

| Etapa | Modelo | Por quê |
|---|---|---|
| Classificação | `openai/gpt-oss-20b` | rápido, barato e com JSON schema `strict` |
| Resposta | `openai/gpt-oss-120b` | melhor texto, mesmo formato de API |

Valores conferidos na documentação do Groq em 23/11/2026 (podem mudar):

- **Preço:** US$0,075/0,30 (20b) e US$0,15/0,60 (120b) por 1 milhão de tokens de
  entrada/saída. Uma pergunta usa uns 3 mil tokens, menos de R$0,01.
- **Plano gratuito:** 30 requisições por minuto, 1.000 por dia e 8 mil tokens por
  minuto por modelo. Por isso o contexto enviado precisa ser enxuto.
- **Dados:** por padrão o Groq não guarda os dados das requisições, mas pode
  registrar até 30 dias para investigar abuso. A conta do time deve ativar o
  **Zero Data Retention** em *Data Controls*. Os dados ficam no Google Cloud,
  nos EUA (transferência internacional, LGPD art. 33); os apelidos reduzem esse
  risco. A documentação não diz se os dados são usados para treinar modelos.

### Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `GROQ_API_KEY` | vazio | Chave do Groq. Só no `.env`, nunca no repositório |
| `GROQ_ROUTER_MODEL` | `openai/gpt-oss-20b` | Classificação |
| `GROQ_ANSWER_MODEL` | `openai/gpt-oss-120b` | Resposta |
| `GROQ_TIMEOUT_SECONDS` | `30` | Tempo máximo de cada chamada |

**Sem chave, sem internet ou com o limite estourado (erro 429):** o painel
mostra os mesmos indicadores em cartões, sem o texto da IA. A demonstração
continua funcionando.

## Tela

Um botão fixo "Perguntar à IA" abre um **painel lateral que não bloqueia a
tela**, para o gestor continuar navegando com a conversa aberta. No celular, o
painel ocupa a tela inteira. A conversa fica no `sessionStorage` e é apagada ao
sair da conta. Fecha com Esc, não prende o foco e anuncia as respostas para
leitores de tela.

## Rastreabilidade

Cada pergunta registra quem perguntou, quando, a intenção e quais pessoas foram
consultadas (os IDs, não os nomes). A pergunta é guardada **com apelidos**, e a
resposta não é guardada.

## Avaliação

`docs/avaliacao-ia.md` vai trazer umas 10 perguntas de teste rodadas com o
seed, a resposta esperada e se o assistente acertou a intenção, as pessoas e os
números. Os testes automatizados usam o Groq simulado, sem chamar a nuvem.

## Entregas

Cada entrega é uma tarefa com um commit e PRs de cerca de 300 linhas.

1. Esboço do assistente (este documento).
2. Cliente do Groq: configuração, tempo limite, erro 429 e saída em JSON.
3. Pessoas visíveis e troca de nomes por apelidos (e de volta).
4. Indicadores minimizados de uma pessoa e da equipe.
5. `POST /api/v1/assistant/ask`: classificar, buscar dados, responder, destrocar
   e registrar.
6. Painel lateral no front.
7. Avaliação, README, arquitetura e notas de versão.

## Decisões em aberto

- **Quem usa:** proposta inicial é quem tem equipe no organograma e o RH
  (`nine_box.view`). O colaborador comum pergunta só sobre si e sobre a
  documentação.
- **Ollama e `intent-router`:** com a classificação feita no Groq sobre a
  pergunta com apelidos, os dois deixam de ser necessários. A remoção fica para
  um PR separado, depois que o time concordar.
- **Conta do Groq:** quem cria a organização e gera a chave. Cada pessoa coloca
  a chave no próprio `.env`.
