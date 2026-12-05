# E4 — Skills, Subagentes e MCPs Utilizados

Recursos de customização e subagentes usados no trabalho do `RF-27`, com o respectivo arquivo de definição e o motivo de cada escolha.

---

## 1. Workspace Skill do projeto: `culture-os-feature`

- **Arquivo no repositório:** [`.agents/skills/culture-os-feature/SKILL.md`](../../.agents/skills/culture-os-feature/SKILL.md)
- **Cópia nesta pasta:** [`E4-skill-culture-os-feature.md`](./E4-skill-culture-os-feature.md)
- **Por que criei e usei:**
  No `Prompt 1` ([E1-prompts-detalhamento.md](./E1-prompts-detalhamento.md)), a IA desconhecia regras internas do Culture OS -> que `app/modules/auth` já tinha `PasswordResetRequest` com HMAC-SHA256 (`RF03`), que `record_audit` (`app/modules/audit.py`) falha sem `actor_id` autenticado, que não há Alembic (mudanças de banco entram no `startup` de `app/main.py`) e que toda rota restrita precisa de chave em `app/modules/permissions/catalog.py` + `require_permission`. Coloquei esse roteiro em uma skill de workspace para ser carregada sob demanda na implementação e na revisão.

---

## 2. Skill nativa consultada: `agy-customizations`

- **Arquivo de definição:** `C:\Users\eucli\.gemini\antigravity\builtin\skills\agy-customizations\SKILL.md` (e `docs/skills.md`)
- **Por que usei:**
  Conferir onde o Antigravity descobre skills versionadas do time (`.agents/skills/<nome>/SKILL.md`), quais campos são obrigatórios no frontmatter YAML (`name` e `description`) e o que deve ficar fixo no `AGENTS.md` em vez de ir para a skill.

---

## 3. Subagentes

### 3.1 `self` (`RF-27 Implementation Developer`, modelo `Gemini 4 Neon (High)`)
- **Tipo:** Subagente isolado do Antigravity (contexto separado, herdando ferramentas do workspace, `AGENTS.md` e skills locais)
- **Por que usei:**
  Executar os prompts reais de implementação (`E3`) sobre o código do Culture OS em uma conversa limpa, sem acesso ao PDF da prova, para validar se a especificação (`E2`) e a skill (`culture-os-feature`) eram suficientes e registrar eventuais falhas reais no código e nos testes.

### 3.2 `browser` (`GitHub Repository Creator`, modelo `flash`)
- **Tipo:** Subagente nativo de navegador do Antigravity
- **Por que usei:**
  Abrir a criação do repositório separado (`https://github.com/Euclidespilon-Neto/g2-rf27`) no navegador integrado, para evitar que commits ou evidências da prova fossem enviados ao repositório da equipe (`BitStudioLabs/culture-os`).

---

## 4. MCPs

- **Servidores MCP:** Nenhum servidor MCP externo foi utilizado; checamos `list_plugin_accounts` e `search_marketplace` para integração com GitHub e seguimos pelo Git local + navegador integrado.
