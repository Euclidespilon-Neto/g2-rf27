# Planejamento da Sprint 2 --- Culture OS (Final)

## Identificação da Sprint

**Sprint:** Sprint 2 --- Evolução do Fluxo de Autenticação e Avaliação
360°\
**Produto:** Culture OS\
**Status:** Planejamento

------------------------------------------------------------------------

# 1. Planejamento da Sprint

A Sprint foi estruturada considerando: - Entregas realizadas
anteriormente; - Pendências do projeto; - Prioridades do backlog; -
Capacidade da equipe.

## Participantes

-   Integrante 1 --- A definir
-   Integrante 2 --- A definir
-   Integrante 3 --- A definir

------------------------------------------------------------------------

# 2. Estado Atual do Projeto

## Entregas anteriores

-   Estrutura inicial do Culture OS.
-   Fluxo inicial da Avaliação 360°.
-   Organização das User Stories e critérios de aceite.

## Pendências

-   Implementação do fluxo de autenticação.
-   Controle de sessão.
-   Proteção de funcionalidades.
-   Evolução da Avaliação 360°.

------------------------------------------------------------------------

# 3. Objetivo da Sprint

Implementar autenticação de usuários, controle de sessão e continuidade
das funcionalidades da Avaliação 360°.

## Critérios de sucesso

-   Login com credenciais válidas funciona.
-   Credenciais inválidas são rejeitadas.
-   Rotas protegidas exigem autenticação.
-   Sessão do usuário é mantida.

------------------------------------------------------------------------

# 4. Fora de Escopo

-   Dashboard completo.
-   IA.
-   Integrações externas.
-   Matriz 9-Box.

------------------------------------------------------------------------

# 5. Capacidade da Sprint

  Integrante     Disponibilidade   Capacidade
  -------------- ----------------- ------------
  Integrante 1   A definir         A definir
  Integrante 2   A definir         A definir
  Integrante 3   A definir         A definir

------------------------------------------------------------------------

# 6. Sprint Backlog

  Item                                      Prioridade
  ----------------------------------------- ------------
  US01 - Implementar Login                  Core
  US02 - Validações do Login                Core
  US03 - Integração com API                 Core
  US04 - Sessão/Token                       Core
  US05 - Associar respostas à perspectiva   Importante
  US06 - Calcular nota de perspectiva       Importante
  US07 - Calcular nota ponderada            Importante
  US08 - Ocultar identidade dos pares       Se sobrar

------------------------------------------------------------------------

# 7. US01 --- Realizar Login

## User Story

Como usuário do sistema,\
Quero realizar login utilizando minhas credenciais,\
Para acessar as funcionalidades disponíveis para o meu perfil.

## Critérios de Aceite

### Cenário 1 --- Login válido

Dado que o usuário possui credenciais válidas,\
Quando informar usuário/e-mail e senha corretamente,\
Então o sistema deve autenticar e redirecionar para Home.

### Cenário 2 --- Login inválido

Dado que o usuário informou credenciais inválidas,\
Quando tentar acessar o sistema,\
Então o sistema deve negar acesso e apresentar mensagem de erro.

### Cenário 3 --- Campos obrigatórios

Dado que existem campos obrigatórios vazios,\
Quando tentar realizar login,\
Então o sistema deve informar os campos pendentes.

------------------------------------------------------------------------

# 8. Subtarefas Login

-   Criar layout da tela.
-   Criar campos de usuário e senha.
-   Implementar validações.
-   Integrar API.
-   Tratar erros.
-   Implementar sessão/token.
-   Proteger rotas.
-   Criar testes.

------------------------------------------------------------------------

# 9. Riscos, Premissas e Dependências

## Premissas

-   Ambiente configurado.
-   Equipe possui acesso ao repositório.
-   Serviços necessários estarão disponíveis.

## Dependências

-   Estrutura de usuários.
-   API de autenticação.
-   Banco configurado.

## Riscos

-   Problemas de integração.
-   Mudanças no modelo de dados.
-   Falta de tempo para testes.

------------------------------------------------------------------------

# 10. Definition of Done

-   Código revisado.
-   Critérios de aceite validados.
-   Testes realizados.
-   Documentação atualizada.
-   Funcionalidade validada.

------------------------------------------------------------------------

# 11. Cerimônias

  Cerimônia         Objetivo
  ----------------- ----------------------------
  Sprint Planning   Definir objetivo e tarefas
  Daily             Acompanhar andamento
  Sprint Review     Apresentar entrega
  Retrospectiva     Melhorar processo

------------------------------------------------------------------------

# 12. Fluxo

User Story → Issue → Sub-issues → Código → Testes → Pull Request → Done
