# Notas de versão

As sprints são semanais, de 03/08 a 13/11/2026. Cada item aponta para o PR ou a
história no GitHub.

## Ajustes depois da versão 1.0 (16–19/11)

- **Presença por permissão:** lançar, corrigir e excluir ocorrências depende só
  das permissões do grupo, e a tela avisa quando o resumo do mês está vazio ou
  não carrega (#337).
- **Pergunte à documentação:** a tela de Documentação ganhou a caixa de busca
  por significado. A pessoa escreve a dúvida, vê os trechos mais parecidos dos
  documentos publicados que pode ver e abre o documento pelo trecho. A busca
  segue os filtros de área e de categoria da tela (#339).

## Sprint 15 (09–13/11) — release final, versão 1.0

Entregue na versão 1.0:

- **Colaboradores:** editar dados cadastrais, desativar e reativar, data de
  admissão, e CPF fora das listas (história #242).
- **Gatilho de incongruência:** alerta roxo ao RH para Estrela com menos de 6
  meses de casa, no 9-Box e no sino (#248).
- **Aceite digital das metas:** a meta só vale depois do aceite do colaborador,
  com trilha de auditoria; mudar o combinado reabre o aceite (#253).
- **Plano de desenvolvimento (PDCA):** o gestor monta objetivos e ações com
  prazo a partir da 360°, e o colaborador marca o que concluiu (#259).
- **Documentação:** README, AGENTS.md, requisitos, arquitetura e estas notas
  (#265).
- **Procedimentos removidos:** o módulo do PR #239 duplicava a Documentação
  por área e saiu do projeto (#291).
- **Documentação com aprovação:** o colaborador envia documentos da própria
  área, e eles só entram na área e na busca depois do gestor e do gerente
  (#295). As categorias são cadastradas pelo RH, sem texto livre (#302).
  O botão Ler abre o documento na própria tela, sem baixar (#310).
- **Tela de presença:** o RH lança, corrige e exclui faltas, atrasos e
  atestados, e cada gestor acompanha o resumo do mês da própria equipe. As
  permissões de presença entram no catálogo, no lugar do papel antigo (#314).
  A Visão geral leva para a Presença pelo pilar 1 e pelos atalhos (#328).
- **Celular:** nenhuma tela rola para o lado em 320 ou 390 px. A barra
  superior encolhe, as tabelas rolam dentro do próprio painel e a matriz do
  9-Box mantém os nomes legíveis (#321).
- **Entrega:** notas de versão, README e roteiro de demonstração para a banca
  (#330).

Ficou para depois da versão 1.0:

- Assistente de IA no chat sobre a documentação, com anonimização antes de
  qualquer chamada externa.
- Fluxo da Banca de Calibração de Rampa (a versão 1.0 tem o alerta).
- Ponto eletrônico: a presença é lançada pelo RH, sem marcação de entrada e
  saída.
- Deploy público.

## Sprint 14 (02–06/11) — bug bash e consolidação

- Navbar superior no padrão de portal, rodapé e página de rotinas (#176–#178).
- Grupos de permissão por rotina e ação, aplicados na API e na tela
  (#179–#185).
- Áreas da empresa, documentação por área com embeddings e busca semântica, e
  navbar conforme o acesso (#217).
- Organograma com supervisor direto, seed de demonstração e 9-Box mais claro e
  restrito pela hierarquia (#218).
- Progresso de metas informado pelo colaborador e aprovado pelo gestor
  (#228, #229).
- Editar e excluir metas (#234).
- Recuperação de senha por e-mail com Mailpit (#236) e foto de perfil (#238).
- Identidade visual: fontes Inter e Plus Jakarta Sans, ícones lucide e paletas
  de cores (#239).
- Correção: o cadastro passa a salvar a carga horária mensal, que zerava o P1.

## Sprint 13 (26–30/10) — pilares e 9-Box

- Avaliação 360° persistida com Likert, pesos corrigidos, pendências,
  encerramento pelo RH, potencial, Eixo X e 9-Box (#84, #135).
- Metas e OKRs: endpoint, cálculo do P2, tela e atalho na Home
  (#92, #95, #97, #98, #99, #100).
- Presença e disciplina: endpoints e indicador na Home (#101, #103, #104).
- Home com dados reais, ações rápidas, cards clicáveis dos pilares e página de
  cadastro de colaborador (#88, #89, #91, #142).
- Navegação lateral recolhível, tema claro e escuro, listagem de colaboradores
  e notificações (#136–#141, #144).
- CI com GitHub Actions (#106) e script do administrador inicial (#86).

## Sprint 12 (19–23/10) — infraestrutura e IA local

- Conteinerização com Docker Compose (#60) e roteador de intenção com Ollama
  local (#63).
- POPs: extração local de DOCX, persistência e busca vetorial com pgvector,
  testes com embeddings reais e limite de upload (#68–#73).
- Validação de usuários e permissões no token (#75) e senhas protegidas no
  cadastro (#78).
- Respostas obrigatórias e envio confirmado da Avaliação 360° (#77, #81) e Home
  com os quatro pilares (#79).

## Sprint 10 (05–09/10) — autenticação

- Sessão e token, Home protegida, redirecionamento após o login, tela de login
  e tratamento de erros (#54, #55, #57, #58, #59).

## Sprints 8 e 9 (21/09–02/10) — Avaliação 360°

- Anonimato dos liderados (#50) e respostas Likert da Avaliação 360° (#51).

## Sprints 5 a 7 (31/08–18/09) — componentes do front

- Cores centralizadas e componentes Button, Text, Header e Footer
  (#23–#36), e planejamento da sprint 2 (#49).

## Sprint 4 (24–28/08) — fundação

- Arquitetura modular do back, cadastro de pessoas e configuração do banco
  (#12–#15, #22).
- Projeto React inicial (#16) e primeira versão da Avaliação 360° com o ciclo
  PDCA (#17–#20).
