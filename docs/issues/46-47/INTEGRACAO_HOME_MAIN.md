# Integração da Home na `main` — issue #47

## Contexto

A issue #46 (sessão e token) foi integrada à `main` pelo PR #54. O PR #55,
referente à #47, foi integrado à branch `feature/session-token`, não à `main`.
Depois, o PR #57 adicionou outra implementação de Login e proteção de rotas
à `main`. Por isso, aplicar a branch antiga da #47 diretamente substituiria
parte do trabalho já integrado pela equipe.

## O que foi feito neste PR

- Criada uma branch limpa, `feature/home-redirect-main`, a partir da `main` atual.
- Mantidos o Login, o redirecionamento, a verificação de `/me` e o tratamento de
  sessão existentes na `main`.
- Substituída a página de demonstração de componentes por uma Home protegida.
- Incluída a ação **Sair** no cabeçalho da Home, usando o `signOut` já existente.
- Mantido o estado de verificação e a opção de tentar novamente quando a API
  falhar por um motivo diferente de HTTP 401.

## Decisão crítica

Não foi feito merge nem cherry-pick integral da antiga branch da #47. Ela
incluía um Login e um roteamento alternativos, o que criaria conflito com o
PR #57. Esta integração acrescenta somente a Home que faltava na `main` e
aproveita a autenticação já consolidada. A validação de `/me` permanece em
`App.tsx`; não há uma segunda requisição redundante na Home.

## Testes e resultado

Em 09/10/2026, no frontend da branch nova:

- `pnpm run test`: 3 testes aprovados, 0 falhas.
- `pnpm run lint`: aprovado.
- `pnpm run build`: aprovado.

A primeira tentativa de executar os testes encontrou `EPERM` ao acessar
`node_modules` no ambiente isolado. Com a permissão de leitura necessária,
testes, lint e build concluíram normalmente. Não houve alteração nas
dependências nem nos arquivos gerados do build.

O fluxo esperado após a integração é: visitante acessa `/` e segue para
`/login`; login válido leva à Home; uma sessão inválida é encerrada; e **Sair**
limpa a sessão e retorna ao Login. A interface final ainda deve ser validada
manualmente no ambiente da equipe antes do merge.
