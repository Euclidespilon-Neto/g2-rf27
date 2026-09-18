# Planejamento da Sprint 2 --- Culture OS

## Identificação da Sprint

**Sprint:** Sprint 2 --- Evolução do Fluxo de Autenticação e Avaliação
360°\
**Produto / Projeto:** Culture OS\
**Status do documento:** Planejamento

------------------------------------------------------------------------

# 1. Objetivo da Sprint

Permitir a evolução das funcionalidades essenciais do Culture OS,
implementando autenticação de usuários, controle de sessão e
continuidade do fluxo da Avaliação 360°.

A Sprint tem como objetivo garantir que usuários consigam acessar o
sistema de acordo com seu perfil e que as funcionalidades protegidas
utilizem autenticação adequada.

## Como saberemos que atingimos o objetivo

-   O usuário consegue realizar login com credenciais válidas.
-   Credenciais inválidas são rejeitadas com mensagem adequada.
-   Usuários autenticados conseguem acessar áreas protegidas.
-   Usuários não autenticados não conseguem acessar funcionalidades
    restritas.
-   O fluxo de autenticação possui tratamento de erros.
-   O sistema mantém a sessão do usuário.

## Fora de escopo desta sprint

-   Dashboard completo.
-   Integrações externas.
-   Funcionalidades de IA.
-   Cálculos avançados da Avaliação 360°.
-   Matriz 9-Box.

------------------------------------------------------------------------

# 2. Sprint Backlog

  ---------------------------------------------------------------------------------
  ID          Item           Critérios de     Estimativa   Prioridade   Status
                             aceite                                     
  ----------- -------------- ---------------- ------------ ------------ -----------
  US01        Implementar    Usuário deve     A definir    Core         A fazer
              Login          informar                                   
                             credenciais,                               
                             autenticar e                               
                             acessar Home                               
                             quando válido.                             

  US02        Implementar    Campos           A definir    Core         A fazer
              validações do  obrigatórios e                             
              Login          formatos                                   
                             inválidos devem                            
                             ser tratados                               
                             antes da                                   
                             autenticação.                              

  US03        Integrar       Frontend deve    A definir    Core         A fazer
              autenticação   enviar                                     
              com API        credenciais e                              
                             tratar respostas                           
                             da API.                                    

  US04        Implementar    Sistema deve     A definir    Core         A fazer
              sessão/token   manter                                     
                             autenticação e                             
                             proteger rotas.                            

  US05        Associar       Respostas devem  5 pts        Importante   A fazer
              respostas à    manter vínculo                             
              perspectiva da com                                        
              avaliação      autoavaliação,                             
                             gestor, pares ou                           
                             liderados.                                 

  US06        Calcular nota  Sistema deve     5 pts        Importante   A fazer
              de uma         consolidar                                 
              perspectiva    respostas                                  
                             válidas.                                   

  US07        Calcular nota  Sistema deve     8 pts        Importante   A fazer
              ponderada da   aplicar pesos                              
              Avaliação 360° definidos e                                
                             gerar resultado                            
                             final.                                     

  US08        Ocultar        Resultados devem 5 pts        Importante   A fazer
              identidade dos preservar                                  
              pares          anonimato dos                              
                             avaliadores.                               
  ---------------------------------------------------------------------------------

------------------------------------------------------------------------

# 3. Definition of Done (DoD)

Um item será considerado concluído quando:

-   Código revisado por outro integrante.
-   Critérios de aceite validados.
-   Testes realizados.
-   Documentação atualizada.
-   Funcionalidade validada em ambiente de teste.
-   Não existir exposição de dados sensíveis.

------------------------------------------------------------------------

# 4. Stories da Sprint 2

## US01 --- Realizar Login

### User Story

Como usuário do sistema,\
Quero realizar login utilizando minhas credenciais,\
Para acessar as funcionalidades disponíveis para o meu perfil.

### Critérios de Aceite

**Cenário 1 --- Login realizado com sucesso**

Dado que o usuário possui credenciais válidas,\
Quando informar usuário/e-mail e senha corretamente,\
Então o sistema deve autenticar o usuário e redirecioná-lo para a Home.

**Cenário 2 --- Credenciais inválidas**

Dado que o usuário informou credenciais inválidas,\
Quando tentar realizar login,\
Então o sistema deve impedir o acesso e apresentar mensagem de erro.

**Cenário 3 --- Campos obrigatórios**

Dado que o usuário não preencheu os campos obrigatórios,\
Quando tentar entrar,\
Então o sistema deve informar os campos pendentes e impedir
autenticação.

------------------------------------------------------------------------

# 5. Subtarefas da US01 --- Implementar Login

## 1.1 Criar layout da tela de Login

-   Criar componente/página de Login.
-   Criar campos necessários.
-   Criar área de mensagens.
-   Garantir responsividade.
-   Implementar estados normal, loading e erro.

## 1.2 Criar campos de usuário/e-mail e senha

-   Criar inputs.
-   Criar validação visual.
-   Controlar estado dos campos.
-   Garantir proteção do campo senha.

## 1.3 Implementar validações

-   Validar obrigatoriedade.
-   Validar formato de e-mail.
-   Impedir envio com erro.

## 1.4 Integrar API de autenticação

-   Consumir endpoint de login.
-   Enviar credenciais.
-   Tratar sucesso e erro.

## 1.5 Implementar tratamento de erros

-   Erro de credencial.
-   API indisponível.
-   Erro inesperado.

## 1.6 Implementar sessão/token

-   Processar token retornado.
-   Armazenar sessão conforme arquitetura.
-   Proteger funcionalidades autenticadas.

## 1.7 Implementar redirecionamento para Home

-   Usuário autenticado acessa Home.
-   Usuário não autenticado retorna para Login.

## 1.8 Criar testes de autenticação

-   Testar sucesso.
-   Testar erro.
-   Testar proteção de rotas.

------------------------------------------------------------------------

# 6. Passo de implementação

1.  Criar Issue principal da User Story.
2.  Criar sub-issues para cada tarefa técnica.
3.  Implementar frontend da autenticação.
4.  Implementar integração com backend.
5.  Configurar sessão/token.
6.  Criar testes.
7.  Realizar Pull Request.
8.  Validar critérios de aceite.
9.  Finalizar Issue.

------------------------------------------------------------------------

# 7. Fluxo da Sprint

User Story\
↓\
Issue GitHub\
↓\
Sub-issues técnicas\
↓\
Código\
↓\
Testes\
↓\
Pull Request\
↓\
Done
