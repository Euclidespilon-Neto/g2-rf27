# Defesa Técnica — Issue #11

## US09 — Ocultar Identidade dos Liderados

**Aluna:** Gabriela de Araújo Reis  
**Disciplina:** Desenvolvimento de Sistemas  
**Issue:** #11 — US09 — Ocultar Identidade dos Liderados

---

# 1. Identificação da Issue

## User Story

**Como** colaborador avaliado,  
**Quero** visualizar os resultados dos liderados sem identificar quem respondeu,  
**Para que** o anonimato dos avaliadores seja preservado.

## Critérios de Aceite

### CA01 — Ocultar nomes

**Dado** que existem respostas enviadas por liderados,  
**Quando** o colaborador visualizar o resultado,  
**Então** o sistema não deve exibir nomes dos liderados avaliadores.

### CA02 — Exibir apenas resultado consolidado

**Dado** que existem respostas anônimas de liderados,  
**Quando** o resultado for apresentado ao avaliado,  
**Então** o sistema deve exibir apenas informações consolidadas que não permitam identificar diretamente os avaliadores.

---

# 2. Questão 1 — Matriz de Rastreabilidade

A US09 está relacionada ao requisito não funcional **RNF03 — Anonimato na Avaliação 360°**.

| Requisito | Critério de Aceite | Classe/Função | Teste | Commit |
|---|---|---|---|---|
| RNF03 | CA01 — Não exibir identidade dos liderados | `AnonymousPerspectiveResult` em `schemas.py` e `get_subordinate_results()` em `router.py` | `test_result_does_not_expose_evaluator_id` | 845fb86, a92dc88, 02799a0 |
| RNF03 | CA02 — Exibir apenas resultado consolidado | `consolidate_subordinate_feedback()` em `service.py` | `test_returns_consolidated_average` | d900357, 02799a0 |
| RNF03 | CA02 — Considerar somente respostas de liderados | `consolidate_subordinate_feedback()` em `service.py` | `test_ignores_feedback_from_other_perspectives` | d900357, 02799a0 |

## Evidências no código

### Schema de resultado anônimo

Arquivo:

`BackEnd/app/modules/assessment/assessment_360/schemas.py`

Foi criado o modelo:

`AnonymousPerspectiveResult`

Esse modelo possui apenas:

- `perspective`
- `responses_count`
- `average_score`

O modelo não possui `evaluator_id`, evitando que o identificador do avaliador seja enviado na resposta destinada ao colaborador avaliado.

### Serviço de consolidação

Arquivo:

`BackEnd/app/modules/assessment/assessment_360/service.py`

Função:

`consolidate_subordinate_feedback()`

Essa função:

1. recebe todos os feedbacks;
2. filtra somente os feedbacks do tipo `SUBORDINATE`;
3. calcula a pontuação dos feedbacks;
4. calcula a média consolidada;
5. retorna somente quantidade de respostas e nota média.

### Endpoint

Arquivo:

`BackEnd/app/modules/assessment/assessment_360/router.py`

Endpoint:

`GET /assessment/360/{assessment_id}/results/subordinates`

Função:

`get_subordinate_results()`

O endpoint busca a avaliação, converte os feedbacks para o modelo interno e chama o serviço de consolidação.

A resposta utiliza `AnonymousPerspectiveResult`, impedindo a exposição do campo `evaluator_id`.

## Quebra encontrada na cadeia de rastreabilidade

Foi identificado o teste:

`test_returns_zero_when_no_subordinate_feedback_exists`

Esse teste valida que, quando não existem avaliações de liderados, o sistema retorna:

- `responses_count = 0`
- `average_score = 0.0`

Porém, esse comportamento não está explicitamente descrito nos critérios de aceite da US09.

Dessa forma, existe a seguinte quebra:

**Teste → comportamento implementado → sem critério de aceite explícito.**

Considero essa quebra um débito técnico aceitável no momento, pois o tratamento evita erro quando ainda não existem avaliações de liderados. Entretanto, o comportamento deveria ser registrado futuramente como um critério de aceite para que requisito, implementação e teste permaneçam completamente rastreáveis.

---

# 3. Questão 2 — Requisitos Funcionais e Não Funcionais

## Requisito Não Funcional

### RNF03 — Anonimato na Avaliação 360°

A implementação atende diretamente ao RNF03.

A identidade do avaliador continua disponível no modelo interno `Feedback360`, pois ela pode ser necessária para operações internas do sistema.

Entretanto, essa informação não é exposta ao colaborador avaliado.

Foi criado um modelo específico de saída, `AnonymousPerspectiveResult`, contendo somente dados consolidados.

Essa separação evita a exposição do `evaluator_id` e preserva o anonimato dos liderados.

## Requisitos Funcionais

A documentação da US09 não associa a história a um requisito funcional específico.

A Issue está explicitamente relacionada ao RNF03.

Embora tenha sido criado um endpoint para consulta do resultado consolidado, não será atribuído a ele um RF que não esteja documentado no projeto.

---

# 4. Questão 3 — Diagrama de Sequência

O diagrama de sequência representa a implementação entregue da US09.

Arquivo PlantUML:commit `d83cd02`

`sequencia.puml`

Imagem exportada:commit `5485142`

`sequencia.png`

![Diagrama de sequência da US09](sequencia.png)

## Fluxo principal

1. O colaborador solicita o resultado dos liderados.
2. O endpoint `get_subordinate_results()` recebe o `assessment_id`.
3. A aplicação procura a avaliação em `fake_assessments_db`.
4. Se a avaliação não existir, a API retorna HTTP 404.
5. Se existir, os feedbacks são convertidos para objetos `Feedback360`.
6. O router chama `consolidate_subordinate_feedback()`.
7. O serviço mantém apenas feedbacks `SUBORDINATE`.
8. Cada feedback é processado por `calculate_feedback_score()`.
9. O sistema calcula a média.
10. O resultado é convertido para `AnonymousPerspectiveResult`.
11. A API retorna somente dados consolidados ao colaborador.

## Caminho alternativo — avaliação inexistente

Caso não seja encontrada uma avaliação com o identificador informado, o endpoint retorna:

`HTTP 404 — Avaliação 360° não encontrada.`

## Caminho alternativo — nenhum feedback de liderado

Caso a avaliação exista, mas ainda não existam feedbacks de liderados, o serviço retorna:

- `responses_count = 0`
- `average_score = 0.0`

Isso evita divisão por zero e permite que a API continue respondendo de forma válida.

## Transação

Não existe uma transação de banco de dados nesta implementação.

O fluxo atual da Avaliação 360° utiliza:

`fake_assessments_db`

que é uma lista Python mantida em memória.

Além disso, a operação implementada pela US09 é somente de leitura e processamento dos dados existentes.

Por esse motivo, nesse fluxo não existem:

- `BEGIN`;
- `COMMIT`;
- `ROLLBACK`.

## Estado em caso de falha

Se ocorrer uma falha durante `calculate_feedback_score()` ou durante a consolidação, a requisição poderá terminar com erro.

Entretanto, a operação da US09 não altera os feedbacks armazenados.

Portanto, não existe risco de um registro ser persistido parcialmente por essa funcionalidade.

A ausência de rollback nesta situação é compatível com a implementação atual, pois a operação é somente de leitura.

## Divergência entre arquitetura planejada e implementação

A arquitetura do Culture OS prevê PostgreSQL para dados estruturados e relacionais.

Entretanto, o módulo atual de Avaliação 360° ainda utiliza `fake_assessments_db`.

O diagrama representa o código realmente entregue, e não a arquitetura futura planejada.

---

# 5. Questão 4 — Declaração de Uso de Inteligência Artificial

Foi utilizada Inteligência Artificial durante o desenvolvimento e documentação da US09.

## Ferramenta

ChatGPT.

## Uso 1 — Interpretação da Issue

A IA foi utilizada para auxiliar na interpretação dos critérios de aceite da US09 e na definição de uma estratégia para preservar a identidade dos avaliadores.

### Prompt resumido

"Analise a US09 do Culture OS e ajude a definir uma implementação que permita apresentar o resultado dos liderados sem revelar a identidade de quem respondeu."

---

## Uso 2 — Implementação

A IA auxiliou na sugestão da estrutura das alterações realizadas em:

- `schemas.py`;
- `service.py`;
- `router.py`.

### Prompt resumido

"Com base no código atual da Avaliação 360°, sugira como criar um resultado consolidado de liderados sem retornar evaluator_id."

As sugestões foram verificadas comparando-as com a estrutura real do projeto antes de serem adicionadas ao repositório.

---

## Uso 3 — Testes

A IA auxiliou na elaboração dos testes da US09.

Foram criados testes para:

- garantir que `evaluator_id` não seja retornado;
- validar a média consolidada;
- garantir que outras perspectivas sejam ignoradas;
- tratar o caso em que não existam respostas de liderados.

### Prompt resumido

"Crie testes para comprovar os critérios de anonimato e consolidação da US09."

---

## Uso 4 — Diagrama de sequência

A IA auxiliou na elaboração inicial do diagrama PlantUML.

O diagrama foi revisado de acordo com o código real da aplicação.

### Divergência identificada

Durante a preparação inicial, foi considerada a arquitetura planejada do Culture OS, que utiliza PostgreSQL.

Ao conferir o código real da Avaliação 360°, foi identificado que esse fluxo ainda utiliza `fake_assessments_db`.

Por isso, o diagrama foi corrigido para representar o armazenamento em memória e indicar explicitamente que não existe transação de banco de dados nesse fluxo.

Essa verificação foi necessária para manter o diagrama como representação **as-built** da implementação.

---

# 6. Testes implementados

Arquivo:

`BackEnd/tests/test_us09_anonymity.py`

Testes:

- `test_result_does_not_expose_evaluator_id`
- `test_returns_consolidated_average`
- `test_ignores_feedback_from_other_perspectives`
- `test_returns_zero_when_no_subordinate_feedback_exists`

Os testes validam tanto os critérios principais da US09 quanto situações de borda da implementação.

---

# 7. Conclusão

A implementação da US09 cria uma separação entre os dados internos da Avaliação 360° e os dados apresentados ao colaborador avaliado.

A identidade do avaliador pode continuar existindo internamente, mas a resposta pública da API utiliza um modelo específico que não contém identificadores individuais.

Os feedbacks de liderados são consolidados antes de serem apresentados, atendendo ao requisito de anonimato previsto no RNF03.
