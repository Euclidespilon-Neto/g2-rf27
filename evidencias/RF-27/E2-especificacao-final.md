# E2 — Especificação Final do RF-27 (Recuperação de Acesso)

Especificação fechada após a revisão do `Prompt 1` ([E1-prompts-detalhamento.md](./E1-prompts-detalhamento.md)) frente ao que já existia em `BackEnd/app/modules/auth/`, `BackEnd/app/modules/permissions/catalog.py` e `FrontEnd/src/pages/Login/PasswordRecovery.tsx`.

---

## 1. História (`story`)

- **Como** colaborador ativo que esqueceu a senha,
- **quero** receber um link temporário no meu e-mail institucional e entrar direto no sistema após trocar a senha,
- **para que** eu recupere o acesso à conta sem acionar o suporte e o RH/administrador saiba quem pediu recuperação.

---

## 2. Decisões sobre as Lacunas e Suposições da IA

No `Prompt 1`, a IA avisou apenas que "30 min" e "3 pedidos" eram sugestões, mas definiu várias outras regras por conta própria:

- **D1 — E-mail digitado e IP em texto puro no log (`RN09` da IA) -> Rejeitei.**
  Em `app/modules/auth/models.py` (`PasswordResetRequest`), nossa equipe já grava `email_digest` e `requester_digest` apenas como `HMAC-SHA256` por LGPD, para evitar que IPs pessoais ou senhas digitadas por engano no campo de e-mail fiquem salvos em claro. Na consulta administrativa, entram apenas pedidos com `user_id` preenchido (colaborador cadastrado), exibindo nome, e-mail institucional, datas e status — sem token e sem IP.

- **D2 — Novo pedido invalida links anteriores na hora (`RN05` da IA) -> Rejeitei.**
  Mantive o fluxo atual de `app/modules/auth/router.py`: links anteriores continuam válidos até vencerem, e todos os pendentes do `user_id` recebem `consumed_at` apenas quando um link é usado com sucesso. Dessa forma, se o e-mail atrasar e a pessoa pedir outro (ou se alguém tentar travar a recuperação de um colega), o primeiro e-mail que chegar continua válido.

- **D3 — Validar ao abrir o link e separar `"Link expirado"` de `"Link inválido"` (Cenários 3 e 4 da IA) -> Rejeitei.**
  Em vez de criar um `GET` público que entregue o estado de cada token, mantive a checagem no `POST /auth/password-reset/confirm` com erro `400` único (`"Link inválido ou vencido."`).

- **D4 — Login automático após redefinir a senha -> Aceitei (exigência do RF-27).**
  Hoje `POST /auth/password-reset/confirm` devolve só `MessageResponse` (`"Senha alterada. Entre com a nova senha."`) e `ResetPassword` (`PasswordRecovery.tsx`) manda o usuário de volta para `/login`. Para atender o RF-27, o endpoint passa a incrementar `user.auth_version += 1` (derruba sessões antigas) e já retorna o novo `Token` JWT para o front-end autenticar na hora.

- **D5 — Papel genérico `"admin"` e tela de auditoria (`RN09` da IA) -> Ajustei para o RBAC do projeto.**
  O Culture OS não usa flag `is_admin`; toda rota restrita passa por `Depends(require_permission(...))` a partir de `app/modules/permissions/catalog.py`. Definimos a permissão `password_resets.view` (*"Ver solicitações de recuperação de senha"*), liberada por padrão para cargos de RH (`HR_ROLES`) e grupos autorizados.

- **D6 — Validade de 30 minutos e token aleatório em hash de uso único (`RN03` e `RN04` da IA) -> Aceitei.**
  Já bate com `secrets.token_urlsafe(32)`, `token_digest` (HMAC-SHA256) e `timedelta(minutes=30)` em `app/modules/auth/router.py`.

- **D7 — Mesma mensagem com ou sem conta e envio em segundo plano (`RN02` e `RNF03` da IA) -> Aceitei.**
  `POST /auth/password-reset/request` responde sempre igual e dispara `send_password_reset` por `BackgroundTasks` (Mailpit no ambiente local), para evitar enumeração de e-mails. Contas com `is_active = False` também não recebem link.

- **D8 — Limite de tentativas (`RN06` da IA: 3 a cada 15 min) -> Ajustei para a janela atual.**
  Mantivemos o limite já implementado em `router.py`: até **3 pedidos por hora por e-mail** e **20 pedidos por hora por origem**.

- **D9 — Política de senha e aviso de troca por e-mail (`RN07` e `RN08` da IA) -> Aceitei.**
  Senha de 6 caracteres até 72 bytes em UTF-8 (limite do `bcrypt`), confirmação igual (`PasswordResetConfirmInput`) e disparo de `send_password_changed` após concluir a troca.

---

## 3. Regras de Negócio Finais

1. **Resposta uniforme no pedido:** `POST /auth/password-reset/request` sempre retorna HTTP `200` com `"Se o e-mail estiver cadastrado, você receberá um link para redefinir sua senha."`.
2. **Contas inativas:** Colaborador com `is_active = False` não recebe e-mail de recuperação (`user_id` salvo como `None` no registro de controle de taxa) e não conclui redefinição.
3. **Limite por janela:** Acima de 3 pedidos/hora para o mesmo `email_digest` ou 20 pedidos/hora para o mesmo `requester_digest`, a rota devolve a mensagem padrão sem gravar novo token nem enviar e-mail.
4. **Validade e uso único:** O token vale por 30 minutos a partir de `created_at` e só pode ser consumido uma vez.
5. **Troca com entrada direta:** Em `POST /auth/password-reset/confirm`, após validar o token e `user.is_active`:
   `hashed_password` atualizado -> `auth_version` incrementado em `+1` -> todos os pedidos abertos daquele `user_id` marcados com `consumed_at = utc_now()` -> `send_password_changed` agendado em segundo plano -> retorno de `Token(access_token=..., token_type="bearer")`.
6. **Consulta pelo administrador/RH:**
   - Permissão `password_resets.view` cadastrada em `app/modules/permissions/catalog.py`.
   - Rota `GET /auth/password-reset/requests` protegida por `Depends(require_permission("password_resets.view"))`, com filtro opcional por data inicial/final (`start_date`, `end_date`).
   - Retorna apenas registros com `user_id IS NOT NULL`, ordenados por `created_at DESC`, contendo: `id`, `user_id`, `employee_name`, `employee_email`, `created_at`, `expires_at`, `consumed_at` e `status` (`"utilizado"` quando `consumed_at` existe; `"expirado"` quando `consumed_at` é nulo e `expires_at <= utc_now()`; `"pendente"` nos demais casos).
   - Nunca expõe `token_digest`, `email_digest`, `requester_digest`, CPF ou IP.

---

## 4. Critérios de Aceite (`Dado / quando / então`)

### CA01 — Pedido para colaborador ativo
- **Dado** que existe uma colaboradora ativa com e-mail `"ana@exemplo.cultureos.com"` e menos de 3 pedidos nos últimos 60 minutos,
- **Quando** ela envia `POST /auth/password-reset/request` com esse e-mail,
- **Então** a API retorna `200` com a mensagem padrão, agenda o envio do link válido por 30 minutos e o pedido aparece como `"pendente"` em `GET /auth/password-reset/requests`.

### CA02 — Pedido para e-mail não cadastrado ou colaborador inativo
- **Dado** um e-mail inexistente ou pertencente a colaborador com `is_active = False`,
- **Quando** ocorre o envio para `POST /auth/password-reset/request`,
- **Então** a API retorna a mesma mensagem `200`, nenhum e-mail é enviado e nenhum endereço/IP em texto puro fica visível na consulta administrativa.

### CA03 — Excesso de pedidos na última hora
- **Dado** que um e-mail já atingiu 3 solicitações nos últimos 60 minutos,
- **Quando** uma 4ª solicitação é enviada,
- **Então** a API responde `200` com a mensagem padrão, sem criar novo token nem disparar e-mail.

### CA04 — Troca de senha com login direto e queda de sessões anteriores
- **Dado** um colaborador ativo com token dentro dos 30 minutos, ainda não consumido, e com um JWT antigo aberto em outra sessão,
- **Quando** ele envia `POST /auth/password-reset/confirm` com senha válida (`6` a `72` bytes) e confirmação igual,
- **Então** a API grava o novo hash, incrementa `auth_version` (o JWT antigo passa a falhar com `401`), marca os links pendentes do colaborador como consumidos, envia o aviso de troca por e-mail e devolve um novo `Token` JWT; feito isso, o front-end salva a sessão no `AuthProvider` e abre direto a área autenticada sem passar por `/login`.

### CA05 — Link vencido, inexistente ou já usado
- **Dado** um token inválido, com `expires_at` vencido ou com `consumed_at` já preenchido,
- **Quando** alguém envia `POST /auth/password-reset/confirm` com esse token,
- **Então** a API responde `400` com `detail: "Link inválido ou vencido."`, sem alterar a senha e sem emitir JWT.

### CA06 — Listagem administrativa para quem tem permissão
- **Dado** uma pessoa autenticada com a permissão `password_resets.view`,
- **Quando** ela consulta `GET /auth/password-reset/requests` (ou abre a seção na interface),
- **Então** recebe a lista ordenada do pedido mais recente para o mais antigo com nome, e-mail institucional, datas e status (`pendente`, `utilizado` ou `expirado`), sem hashes, tokens, CPF ou IP.

### CA07 — Recusa para quem não tem permissão (`403`)
- **Dado** um colaborador autenticado sem a permissão `password_resets.view`,
- **Quando** ele chama `GET /auth/password-reset/requests`,
- **Então** a API retorna `403`, e a interface esconde o acesso usando `usePermissions()`.

---

## 5. Tarefas (`tasks`)

1. `BackEnd`: alterar `POST /auth/password-reset/confirm` em `app/modules/auth/router.py` para retornar `Token` com o novo `auth_version`.
2. `BackEnd`: adicionar `password_resets.view` em `app/modules/permissions/catalog.py` e criar `GET /auth/password-reset/requests` com status calculado e filtro por período.
3. `FrontEnd`: atualizar `ResetPassword` (`PasswordRecovery.tsx`) e `api/auth.ts` para salvar o token retornado no contexto de autenticação e redirecionar direto para o sistema, além de exibir os pedidos para quem possui `password_resets.view`.
4. `Tests`: adicionar casos no `unittest` do back-end e no `Vitest` do front-end cobrindo login direto, invalidação da sessão anterior e `200`/`403` da rota administrativa.
