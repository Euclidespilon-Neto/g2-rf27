# Requisitos do Culture OS

Cada requisito aponta para a história (issue) ou o PR em que foi entregue. Os
critérios de aceite completos estão nas issues do GitHub.

## Requisitos funcionais

### Acesso e conta

| ID | Requisito | Origem |
|---|---|---|
| RF01 | A pessoa entra com e-mail e senha e recebe um token JWT; colaborador inativo não entra. | #46, #47, PR #57 |
| RF02 | Rotas e telas exigem sessão válida; sessão expirada volta para o login. | #47, PR #54 |
| RF03 | A pessoa pede a redefinição da senha por e-mail e cria uma nova pelo link. | PR #236 |
| RF04 | A pessoa envia e remove a foto de perfil, que aparece no menu do usuário. | PR #238 |
| RF05 | A interface tem tema claro e escuro e cinco paletas de cores. | PR #138, PR #239 |

### Permissões e rotinas

| ID | Requisito | Origem |
|---|---|---|
| RF06 | O RH cria grupos, define permissões por rotina e ação (ver, cadastrar, alterar, excluir e responder) e coloca pessoas nos grupos. | #155 |
| RF07 | A API recusa com 403 toda ação sem permissão; a tela esconde o que a pessoa não pode fazer. | #155 |
| RF08 | `/rotinas` lista só as rotinas liberadas para a pessoa. | #149 |
| RF09 | A navbar mostra só os links que fazem sentido para o acesso da pessoa. | #188 |

### Pessoas e organização

| ID | Requisito | Origem |
|---|---|---|
| RF10 | O RH cadastra colaboradores com senha protegida, área, supervisor, carga horária e data de admissão. | PR #78, #186, #242 |
| RF11 | O RH edita os dados cadastrais e desativa ou reativa colaboradores; ninguém desativa a si mesmo. | #242 |
| RF12 | As listas de colaboradores não trazem CPF. | #242 |
| RF13 | O RH cria áreas e liga cada colaborador a uma área só. | #186 |
| RF14 | O organograma mostra a empresa em árvore pelo supervisor direto, sem dados pessoais; quem pode alterar colaboradores muda área e supervisor, sem formar ciclos. | #189 |

### Documentação

| ID | Requisito | Origem |
|---|---|---|
| RF15 | O colaborador envia documentos (DOCX, TXT ou MD, até 10 MB) da própria área, e o RH de qualquer área; o texto vira trechos com embeddings locais no pgvector. | #187, #295 |
| RF16 | Cada pessoa vê a documentação da própria área; quem tem permissão vê todas. | #187 |
| RF17 | A busca semântica devolve os trechos mais parecidos com a pergunta, respeitando as áreas e só com documentos publicados. A tela de Documentação tem a caixa "Pergunte à documentação". | #187, #295, #339 |
| RF33 | O documento só é publicado depois da aprovação do gestor e, em seguida, do gerente de quem enviou; a devolução exige motivo e fica no histórico. | #295 |
| RF34 | O RH cadastra as categorias da documentação; quem envia escolhe da lista, e a lista filtra por categoria. | #302 |

### Pilar 1: presença

| ID | Requisito | Origem |
|---|---|---|
| RF18 | O RH registra faltas e atrasos, justificados ou não, e consulta o P1 (absenteísmo) do mês. | PR #101, PR #103 |
| RF35 | Quem tem permissão lança, corrige e exclui ocorrências de presença pela tela, nunca as próprias; cada pessoa vê a própria presença e a da equipe abaixo dela, e o RH vê todos. | #314 |
| RF36 | A tela de presença mostra o resumo do mês por pessoa: horas previstas, faltas justificadas e não justificadas, atrasos e absenteísmo. | #314 |

### Pilar 2: metas e OKRs

| ID | Requisito | Origem |
|---|---|---|
| RF19 | Quem tem permissão cadastra, edita, cancela e exclui metas. | PR #92, #230 |
| RF20 | A meta só vale depois do aceite digital do dono; o aceite fica numa trilha de auditoria e é reaberto quando o combinado muda. | #253 |
| RF21 | O colaborador informa o progresso; o valor só vale depois que o supervisor ou o RH aprova. Recusa exige motivo. | #219 |
| RF22 | O P2 considera só metas aceitas e conta no máximo 100% por meta. | #107, #253 |

### Pilar 3: Avaliação 360°

| ID | Requisito | Origem |
|---|---|---|
| RF23 | O RH cadastra perguntas Likert de 1 a 5 e abre ciclos com participantes por perspectiva. | PR #51, #107 |
| RF24 | Cada participante responde e envia; perguntas obrigatórias precisam de resposta; envio duplicado é recusado. | #3, #4 |
| RF25 | A nota usa os pesos Gestor 50%, Pares 30% e Autoavaliação 20%; com menos de 2 pares ou liderados, as médias dessas perspectivas ficam ocultas. | PR #50, #107 |
| RF26 | O gestor monta o plano de desenvolvimento (PDCA) com objetivos e ações com prazo; o avaliado marca o que concluiu. | #259 |

### Pilar 4 e 9-Box

| ID | Requisito | Origem |
|---|---|---|
| RF27 | A liderança registra o potencial da própria equipe; ninguém avalia o próprio potencial. | #107, #191 |
| RF28 | O 9-Box cruza desempenho e potencial e mostra a conta de cada pessoa e o significado de cada quadrante. | #191 |
| RF29 | Cada pessoa vê o próprio 9-Box e o da equipe abaixo dela; a empresa inteira só com permissão. | #191 |
| RF30 | Estrela com menos de 6 meses de casa gera alerta de incongruência para o RH. | #248 |

### Notificações e demonstração

| ID | Requisito | Origem |
|---|---|---|
| RF31 | O sino avisa de avaliações pendentes, metas para aceitar, progressos e documentos para aprovar, prazos de metas e incongruências. | PR #140, #219, #248, #253 |
| RF32 | Um seed cria uma empresa fictícia completa pela própria API, com `--reset`. | #190 |

## Regras de negócio

- **Desempenho (eixo X):** 60% Metas + 40% Avaliação 360° − 5 pontos por falta
  sem justificativa nos últimos 12 meses, com desconto máximo de 20 e nota
  mínima 0.
- **Potencial (eixo Y):** média de aprendizado, liderança e ambição (1 a 5),
  convertida para 0 a 100. Vale o questionário mais recente.
- **Faixas:** baixo abaixo de 50, médio de 50 a 74,9 e alto a partir de 75.
- **Quadrantes:** Enigma, Forte Potencial, Estrela, Questionável, Mantenedor,
  Forte Desempenho, Insuficiente, Eficaz e Especialista.
- **Sem posição:** sem metas aceitas, 360° concluída ou potencial, a pessoa fica
  fora da matriz, com o que falta.
- **Hierarquia:** "equipe" é todo mundo abaixo da pessoa no organograma, em
  qualquer nível.
- **Incongruência:** Estrela com menos de 183 dias de casa.

## Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | **Segurança:** senhas com bcrypt, token JWT com versão (troca de senha invalida sessões), permissão checada no servidor em toda rota. |
| RNF02 | **LGPD:** CPF fora das listas e do organograma; dados de exemplo fictícios; IA local para não enviar texto a terceiros. |
| RNF03 | **Privacidade da 360°:** quem avaliou nunca aparece nas respostas; médias com poucas respostas ficam ocultas. |
| RNF04 | **Portabilidade:** tudo sobe com Docker Compose; o modelo de embeddings fica em volume. |
| RNF05 | **Qualidade:** testes automatizados no back e no front, lint e tipagem sem erros antes do merge. |
| RNF06 | **Acessibilidade:** campos com rótulo, papéis ARIA e navegação por teclado; tema claro e escuro. |
| RNF07 | **Idioma:** interface, mensagens e documentação em português do Brasil. |
