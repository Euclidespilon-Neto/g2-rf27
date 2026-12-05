# E3 — Prompts usados na implementação (RF-27)

Registro integral dos prompts enviados na etapa de implementação do `RF-27`, das respostas do agente e dos erros levantados na revisão humana e na execução dos testes.

---

## Prompt 1 — Início da implementação a partir de E2 e da skill do projeto

- **Data:** 04/12/2026
- **Modelo:** Gemini 4 Neon (High) via subagente isolado (`self` — `RF-27 Implementation Developer`)
- **Contexto carregado automaticamente:** `AGENTS.md` (versão atualizada em `E5`), skill `.agents/skills/culture-os-feature/SKILL.md` (`E4`) e `evidencias/RF-27/E2-especificacao-final.md` (`E2`).

### Prompt enviado (original)

```text
Preciso que implemente a RF-27 utilizando os requisitos e orientações presentes em evidencias/RF-27/E2-especificacao-final.md. Caso algo não fique claro me informe aqui antes de supor ou inventar mais alguma coisa.
```

### Resposta da IA (original)

> Li `evidencias/RF-27/E2-especificacao-final.md` e revisei os arquivos atuais do back-end e front-end. Quase tudo está bem fechado, mas há 2 pontos que não ficaram explícitos na especificação e prefiro confirmar com você antes de implementar:
>
> 1. **Onde exibir a consulta administrativa de solicitações de recuperação de senha (`password_resets.view`) no Front-end (e se entra em `/rotinas`)?**
>    - **Opção A (página dedicada + rotina):** criar uma página própria (ex.: `/recuperacoes-senha`), registrar a rotina em `BackEnd/app/modules/routines/service.py` (grupo `"Administração"`, permissão `password_resets.view`, ajustando `test_routines_endpoint.py` de 17 para 18 rotinas) e esconder o acesso/exibição com `usePermissions()`. (Também pergunto se quer link na `Topbar` ou apenas em `/rotinas` / página própria.)
>    - **Opção B (seção em página existente):** exibir como uma seção dentro de uma página já existente (por exemplo, `PermissionsPage` em `/permissoes` ou `EmployeesPage` em `/employees`), controlada por `usePermissions()?.has("password_resets.view")`.
>    - Em qualquer opção: a interface também deve incluir os campos de filtro por data inicial/final (`start_date` e `end_date`), certo?
>
> 2. **Tipo e validação de `start_date` e `end_date` em `GET /auth/password-reset/requests`:**
>    - Seguir o padrão do `attendance/router.py` usando `date` (`YYYY-MM-DD`), tratando o período de forma inclusiva (`created_at >= start_date 00:00:00` e `created_at < (end_date + 1 dia) 00:00:00`) e retornando `422` quando `start_date > end_date`? Ou prefere `datetime`?
>
> Assim que confirmar esses dois pontos, sigo com a implementação completa (back-end, front-end e testes).

---

## Prompt 2 — Resposta às dúvidas e geração do código

- **Data:** 04/12/2026
- **Modelo:** Gemini 4 Neon (High) (mesma sessão do subagente)

### Prompt enviado (original)

```text
1 - Opção B
2- datetime
```

### Arquivos gerados/alterados pela IA no projeto de referência

- **Back-end:**
  - `BackEnd/app/modules/permissions/catalog.py` -> adicionada permissão `password_resets.view`
  - `BackEnd/app/modules/auth/schemas.py` -> adicionados `PasswordResetStatus` e `PasswordResetRequestSummary`
  - `BackEnd/app/modules/auth/service.py` -> criada `list_password_reset_requests` com validação `start_date > end_date` (`422`), conversão para UTC naive e cálculo de status
  - `BackEnd/app/modules/auth/router.py` -> `POST /auth/password-reset/confirm` alterado para retornar `Token` (login automático) e criada rota `GET /auth/password-reset/requests` com `require_permission("password_resets.view")`
  - `BackEnd/tests/test_password_reset.py` -> novos cenários de teste no back-end
- **Front-end:**
  - `FrontEnd/src/api/auth.ts` -> ajuste do retorno de `confirmPasswordReset` e criação de `listPasswordResetRequests`
  - `FrontEnd/src/pages/Login/PasswordRecovery.tsx` -> `ResetPassword` passou a chamar `signIn(response)` e `redirectTo("/")`
  - `FrontEnd/src/pages/PasswordResetRequestsSection.tsx` e `.css` -> seção com filtros `datetime-local` e tabela de solicitações
  - `FrontEnd/src/pages/EmployeesPage.tsx` e `EmployeesPage.test.tsx` -> inclusão da seção condicionada a `permissions?.has("password_resets.view")`
  - `FrontEnd/src/pages/Login/PasswordRecovery.test.tsx` -> novo arquivo de testes

---

## Revisão Humana e Erros Encontrados (Evidência de Falha na Implementação)

Ao revisar o código gerado e rodar `npm test` (`vitest run`) no front-end, foram encontrados **3 problemas reais**:

1. **Falha no teste automatizado existente (`FrontEnd/src/auth/passwordRecovery.test.tsx`):**
   - A IA criou um arquivo novo (`FrontEnd/src/pages/Login/PasswordRecovery.test.tsx`) para testar o `CA04` (login automático), porém **não atualizou** o teste já existente em `FrontEnd/src/auth/passwordRecovery.test.tsx`.
   - Ao executar `vitest run`, o teste `redefine a senha com o token do link e remove o token do endereço` falhou (`src/auth/passwordRecovery.test.tsx (9 tests | 1 failed)`), pois ainda simulava o contrato antigo `{ message: 'ok' }` em vez do novo `Token` JWT.

2. **Acoplamento indevido de permissão no `CA06`/`CA07` (`FrontEnd/src/pages/EmployeesPage.tsx`):**
   - Como a resposta `"1 - Opção B"` não disse qual página existente usar, a IA escolheu `EmployeesPage.tsx` por conta própria.
   - Porém `EmployeesPage` carrega `listEmployees()` (`GET /employees`) ao abrir. Se um usuário ou grupo receber **apenas** `password_resets.view` (sem acesso à listagem de colaboradores), a página inteira depende de `EmployeesPage` e não isola de forma independente a consulta de recuperação de senha.

3. **Status impreciso em múltiplos pedidos do mesmo colaborador (`CA04` + `CA06`):**
   - Em `BackEnd/app/modules/auth/router.py` (`confirm_password_reset`), para cumprir a invalidação dos links anteriores pendentes do mesmo `user_id`, a query grava `consumed_at = now` em **todos** os pedidos abertos daquele colaborador.
   - Em `BackEnd/app/modules/auth/service.py` (`_status_for`), qualquer registro com `consumed_at is not None` recebe o status `"utilizado"`.
   - Resultado: se um colaborador pedir 2 links e usar apenas o 2º, os **dois** registros aparecem para o administrador como `"utilizado"`, em vez de diferenciar o link realmente usado do link invalidado.
