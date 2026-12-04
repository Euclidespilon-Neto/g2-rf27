# E1 — Prompts usados para detalhar o requisito (RF-27)

Prompts enviados na análise do `RF-27`, mantidos exatamente como foram escritos.

---

## Prompt 1 — Análise inicial sem contexto do repositório

- **Data:** 04/12/2026
- **Modelo:** Claude Opus 5.5 - Extra
- **Resultado:** Levantou as lacunas do enunciado, porém assumiu regras sem avisar por não ter acesso ao `AGENTS.md` nem a `app/modules/auth`.

### Prompt enviado (original)

```text
RF-27 – Recuperação de acesso
Como usuário que esqueceu a senha, quero recuperar o acesso à minha conta pelo e-mail
cadastrado, para não depender do suporte. O processo deve ser rápido e seguro. O link
enviado deve funcionar por um tempo limitado. Depois de trocar a senha, o usuário já deve
entrar direto no sistema. O administrador quer saber quem pediu recuperação de senha.
```

### Resposta da IA (original)

O RF-27 está certo na intenção, mas do jeito que está escrito não dá para implementar nem testar sem adivinhar. Abaixo estão os pontos vagos, um conflito de segurança para levar ao cliente e uma versão refinada com critérios de aceitação.

#### 1. O que está vago

| Trecho | Problema | O que definir |
|---|---|---|
| "rápido" | Não dá para medir | Ex.: o e-mail chega em até 2 min |
| "seguro" | Não diz o que testar | Transformar em regras concretas (seção 3) |
| "tempo limitado" | Quanto tempo? | Ex.: 30 min |
| "entrar direto" | E as outras sessões abertas? E se o sistema tiver 2FA? | Ver seção 2 |
| "o admin quer saber quem pediu" | Onde ele vê isso? Com quais dados? Guardado por quanto tempo? | Tela de auditoria e prazo de retenção (o IP é dado pessoal pela LGPD) |
| (não fala) | E-mail não cadastrado, link reutilizado, link expirado, vários pedidos seguidos, regras da nova senha | Cada um precisa de uma regra explícita |

O texto também mistura RF com RNF ("rápido" e "seguro" são não funcionais), então vale separar.

#### 2. Conflito: login automático depois da troca

A OWASP recomenda não autenticar o usuário automaticamente após a redefinição: segundo o guia, isso deixa o código de autenticação e de sessão mais complexo e aumenta a chance de surgirem vulnerabilidades. Isso já apareceu como bug de verdade. Num provedor de hospedagem, quem interceptasse o link de redefinição conseguia tomar a conta, porque o sistema logava a pessoa sem pedir a senha nova.

O login automático não é proibido, mas é o cliente quem decide, sabendo do risco. Há duas saídas:
- **Manter o login automático**, encerrando todas as outras sessões e mandando um e-mail avisando da troca.
- **Mandar para a tela de login** com o e-mail já preenchido. É um passo a mais para o usuário, mas fica bem mais simples de fazer com segurança.

#### 3. Versão refinada

**História:** Como usuário que esqueceu a senha, quero redefini-la por um link enviado ao meu e-mail cadastrado, para recuperar o acesso sem depender do suporte.

**Regras de negócio**
- **RN01:** A tela "Esqueci minha senha" pede só o e-mail.
- **RN02:** A mensagem exibida é sempre a mesma, exista ou não a conta, para ninguém conseguir testar quais e-mails estão cadastrados.
- **RN03:** O link leva um token criado por um gerador aleatório criptograficamente seguro e longo o bastante para não ser adivinhado. O token só pode ser usado uma vez e fica guardado no banco apenas como hash.
- **RN04:** O link expira em 30 minutos.
- **RN05:** Um novo pedido invalida os links anteriores que ainda não foram usados.
- **RN06:** Cada conta tem um limite de pedidos (ex.: 3 a cada 15 min). Sem isso, um atacante consegue lotar a caixa de entrada da vítima.
- **RN07:** A nova senha segue a mesma política de senha do cadastro.
- **RN08:** Depois da troca, o token deixa de valer, os outros tokens pendentes e as demais sessões são encerrados e o usuário recebe um e-mail avisando da alteração. O que acontece em seguida (login automático ou tela de login) depende da decisão da seção 2.
- **RN09:** Todo pedido gera um registro de auditoria com e-mail informado, data/hora, IP e status (solicitado / concluído / expirado). O admin consulta esses registros com filtro por período.

**Requisitos não funcionais**
- **RNF01:** O e-mail é entregue em até 2 minutos após o pedido.
- **RNF02:** Todo o fluxo roda sobre HTTPS.
- **RNF03:** O pedido demora o mesmo tempo para responder com ou sem conta cadastrada, o que se consegue enviando o e-mail em segundo plano.

#### 4. Critérios de aceitação

```gherkin
# language: pt
Funcionalidade: Recuperação de acesso

  Cenário: Pedido com e-mail cadastrado
    Dado que existe uma conta com o e-mail "ana@exemplo.com"
    Quando eu solicito a recuperação para "ana@exemplo.com"
    Então vejo "Se o e-mail estiver cadastrado, você receberá um link"
    E um link válido por 30 minutos é enviado para "ana@exemplo.com"
    E o pedido aparece no registro de auditoria

  Cenário: Pedido com e-mail não cadastrado
    Quando eu solicito a recuperação para "naoexiste@exemplo.com"
    Então vejo a mesma mensagem do cenário anterior
    E nenhum e-mail é enviado
    E o pedido aparece no registro de auditoria

  Cenário: Link expirado
    Dado que recebi um link há mais de 30 minutos
    Quando eu abro o link
    Então vejo "Link expirado" e a opção de pedir um novo

  Cenário: Link já utilizado
    Dado que já redefini minha senha com um link
    Quando eu abro o mesmo link de novo
    Então vejo "Link inválido" e não consigo trocar a senha

  Cenário: Troca bem-sucedida
    Dado que abri um link válido
    Quando eu informo uma nova senha que atende à política
    Então estou autenticado no sistema
    E minhas outras sessões são encerradas
    E recebo um e-mail avisando da troca de senha
```

Os 30 min e o limite de 3 pedidos são só sugestões; quem bate o martelo é o cliente.

Isso é para uma entrega de Engenharia de Requisitos ou você vai implementar? Se for implementar, me diz a stack que eu te guio pelo fluxo passo a passo.
