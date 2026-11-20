# Roteiro de demonstração

Passo a passo para apresentar o Culture OS com a empresa fictícia do seed. A
apresentação completa leva cerca de 20 minutos. Cada bloco diz quem entra e o
que mostrar.

## Antes de começar

```bash
docker compose up -d postgres redis mailpit
docker compose up -d --build --no-deps backend frontend
docker compose exec backend python -m app.scripts.seed --reset --password '<senha da apresentação>'
```

- Todas as pessoas do seed usam a senha passada em `--password`. Não escreva
  essa senha em slides, issues ou neste arquivo.
- A aplicação abre em http://localhost e o Swagger em
  http://localhost:8000/docs.
- Deixe uma janela anônima aberta para trocar de pessoa sem sair da outra.

## Quem é quem

| Pessoa | E-mail | Papel na demonstração |
|---|---|---|
| Helena Prado | `helena.prado@exemplo.cultureos.com` | RH, vê e faz tudo |
| Rafael Monteiro | `rafael.monteiro@exemplo.cultureos.com` | Diretor, grupo Liderança |
| Marcos Teixeira | `marcos.teixeira@exemplo.cultureos.com` | Gerente de Tecnologia |
| Juliana Rocha | `juliana.rocha@exemplo.cultureos.com` | Tech lead, gestora do Pedro, da Camila e do Thiago |
| Pedro Alves | `pedro.alves@exemplo.cultureos.com` | Colaborador comum |
| Gabriel Costa | `gabriel.costa@exemplo.cultureos.com` | Colaborador com meta para aceitar |

## 1. Acesso e permissões (Helena)

1. Entrar como Helena. A **Visão geral** mostra os indicadores dos quatro
   pilares.
2. Abrir **Permissões**: os grupos "Liderança (seed)" e "Analistas de RH
   (seed)" e a tabela de rotina por ação (ver, cadastrar, alterar, excluir e
   responder).
3. Abrir **Rotinas** para mostrar o que a Helena pode fazer. Depois, comparar
   com o Pedro no bloco 7.

## 2. Pessoas e organograma (Helena)

1. **Colaboradores**: busca, edição e desativação. O CPF não aparece na lista.
2. **Organograma**: Rafael no topo, gerentes abaixo e as equipes de cada um.
3. **Áreas**: as cinco áreas e quem está em cada uma.

## 3. Pilar 1, presença (Helena e Juliana)

1. Como Helena, abrir **Presença**, clicar em **Ver** no Pedro e lançar um
   atraso de 1 h com a observação "Trânsito".
2. Mostrar o resumo do mês: horas previstas, faltas, atrasos e absenteísmo.
3. Como Juliana, abrir **Presença**: ela vê só ela e a equipe, sem o formulário
   de lançamento.

## 4. Pilar 2, metas e aceite (Gabriel, Pedro e Juliana)

1. Como Gabriel, abrir **Metas**: a última meta espera o **aceite digital**.
   Aceitar e mostrar a trilha de auditoria.
2. O seed deixa o Pedro com um progresso de meta aguardando a gestora. Como
   Pedro, mostrar o pedido em **Metas**: o valor da meta ainda não mudou.
3. Como Juliana, aprovar o progresso do Pedro. A meta só muda depois da
   aprovação, e recusar exige motivo.

## 5. Pilar 3, avaliação 360° e PDCA (Helena e Juliana)

1. Como Helena, abrir **Avaliação** e mostrar os ciclos concluídos, as notas
   por perspectiva e o anonimato (com menos de 2 pares, a média dos pares fica
   oculta).
2. O ciclo do Gabriel aguarda a resposta do gestor.
3. Como Juliana, abrir o plano de desenvolvimento (PDCA) do Thiago, com
   objetivos e ações com prazo.

## 6. Pilar 4, 9-Box (Helena e Juliana)

1. Como Helena, abrir **9-Box**: a explicação de cada eixo e a matriz com as 15
   pessoas posicionadas. Clicar numa pessoa para ver a conta.
2. Mostrar o **alerta de incongruência** do Lucas Martins: Estrela com menos
   de 6 meses de casa.
3. Como Juliana, abrir o 9-Box: ela vê só a própria equipe.

## 7. Documentação por área (Pedro, Juliana e Marcos)

1. Como Pedro, abrir **Documentação**. A área vem travada em Tecnologia. O
   "Checklist de deploy" está aguardando a Juliana.
2. Clicar em **Ler** num documento publicado: ele abre na tela, sem baixar.
3. Em **Pergunte à documentação**, escrever "como faço o deploy?". Aparecem os
   trechos mais parecidos, só da Tecnologia, com a semelhança de cada um.
   **Ler documento** abre o documento do trecho. O "Checklist de deploy" ainda
   não aparece, porque só entra na busca depois de publicado.
4. Como Juliana, marcar **Aguardando minha aprovação** e aprovar o checklist,
   que segue para o Marcos.
5. Como Marcos, aprovar o checklist e mostrar o histórico com os três passos.
   Fazendo a mesma pergunta de novo, o checklist passa a aparecer.
6. Como Pedro, abrir **Rotinas** e comparar com as da Helena.

## 8. Celular

Abrir qualquer tela com a largura de um celular (ferramentas do navegador,
390 px). A barra vira menu e as tabelas rolam dentro do próprio painel.

## Perguntas que a banca costuma fazer

- **Onde ficam os arquivos enviados?** No PostgreSQL, junto com área,
  situação e permissões. A pasta `arquivos/` é versionada no git e não recebe
  uploads.
- **A IA manda dados para fora?** Não. Os embeddings são gerados localmente
  (fastembed) e ficam no pgvector. A pergunta feita em "Pergunte à
  documentação" também não sai do servidor.
- **Como as permissões são garantidas?** Na API, com `403`. Esconder um botão
  na tela é só conforto. Os testes do back cobrem os dois lados.
