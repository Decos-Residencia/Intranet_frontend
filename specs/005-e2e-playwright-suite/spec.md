# Feature Specification: Suíte E2E rigorosa do frontend, separada por partes

**Feature Branch**: `005-e2e-playwright-suite`

**Created**: 2026-12-01

**Status**: Draft

**Input**: User description: "Suíte E2E rigorosa com Playwright para o frontend da Intranet Hospital Decós, separada por partes (módulos) para testes independentes e reexecutáveis pelo time. Partes: (1) visitante/rotas públicas e guarda de rotas privadas; (2) autenticação: login, senha errada, logout, refresh token, esqueci a senha, redefinir por e-mail, senha temporária e troca obrigatória com as regras de senha forte; (3) navegação e permissões por perfil; (4) conteúdo: avisos, eventos, documentos, FAQ, diretório e ramais, aniversariantes; (5) área pessoal: perfil, configurações, agenda, Meu painel, notificações; (6) chamados: TI, evento adverso, Meus chamados, fila do ADMIN; (7) administração: usuários, setores, acessos, funcionalidades, notícias, eventos, FAQ, documentos, indicadores, auditoria; (8) qualidade transversal: sem erros de JS/console/5xx, celular sem rolagem horizontal, acessibilidade básica, tema escuro. Roda contra o backend real local, com relatório por parte e capturas de tela. Os defeitos encontrados devem ser registrados."

## User Scenarios & Testing *(mandatory)*

Os "usuários" desta feature são o time de QA e os desenvolvedores da Intranet: eles rodam a suíte antes de abrir ou aprovar um PR. Cada parte é uma história independente: dá para rodar só ela, ler o relatório dela e corrigir o que ela apontar.

### User Story 1 - Visitante e guarda de rotas (Priority: P1)

Quem rodar a parte 1 confirma que a Intranet aberta sem login mostra apenas o conteúdo institucional (Início, Avisos, Eventos, Documentos gerais, FAQ) e que qualquer tela de colaborador devolve o visitante ao Início com o aviso de área restrita.

**Why this priority**: é a primeira tela que qualquer pessoa vê, e um vazamento de tela privada é um problema de segurança.

**Independent Test**: rodar só a parte 1, sem nenhum login, e ler o relatório dela.

**Acceptance Scenarios**:

1. **Given** um visitante sem sessão, **When** abre cada tela pública, **Then** a tela carrega sem erro e sem dados de colaborador.
2. **Given** um visitante sem sessão, **When** abre o endereço de qualquer tela privada ou de administração, **Then** volta ao Início e vê o aviso "Essa área é para colaboradores".
3. **Given** um visitante, **When** clica em "Entrar", **Then** vê o formulário de login, e o endereço de login aberto direto numa aba nova cai no Início (comportamento intencional).

---

### User Story 2 - Autenticação e senha forte (Priority: P1)

Quem rodar a parte 2 confirma login, recusa de senha errada, logout, renovação automática da sessão, pedido de recuperação de senha, redefinição pelo link, senha temporária com troca obrigatória e as regras de senha forte (8 caracteres, maiúscula, minúscula, número, caractere especial) em todas as telas de senha, com o mesmo veredito que o servidor.

**Why this priority**: sem autenticação nada mais funciona, e a regra de senha forte é a mudança mais recente.

**Independent Test**: rodar só a parte 2 com o ADMIN do seed e um colaborador de demonstração.

**Acceptance Scenarios**:

1. **Given** o formulário de login, **When** a senha está errada, **Then** a pessoa continua no login e vê uma mensagem de erro.
2. **Given** uma sessão cujo token de acesso ficou inválido, **When** a pessoa navega, **Then** a sessão se renova sozinha sem pedir login.
3. **Given** um colaborador com senha temporária, **When** entra, **Then** só consegue abrir "Trocar senha" até definir a sua, e qualquer outro endereço o devolve para lá.
4. **Given** qualquer tela de senha (Redefinir do ADMIN, Trocar senha, Redefinir por e-mail), **When** a pessoa digita, **Then** cada regra cumprida fica verde, e uma senha que viola qualquer regra é barrada antes de ir ao servidor com uma mensagem que diz o que falta.
5. **Given** a recuperação de senha, **When** a pessoa pede o link e o usa, **Then** define a senha nova e entra com ela; **When** usa o mesmo link de novo, **Then** vê que o link é inválido.
6. **Given** uma sessão ativa, **When** a pessoa sai, **Then** volta a ser visitante e as telas privadas deixam de abrir.

---

### User Story 3 - Navegação e permissões por perfil (Priority: P1)

Quem rodar a parte 3 confirma que o menu e as telas respeitam o perfil: o ADMIN abre tudo; o colaborador comum não vê nem abre telas de gestão; uma funcionalidade desligada pelo ADMIN some do menu e o endereço dela devolve ao Início com aviso.

**Why this priority**: o acesso por perfil foi a mudança central da feature 004.

**Independent Test**: rodar só a parte 3 com um ADMIN e um colaborador comum.

**Acceptance Scenarios**:

1. **Given** o ADMIN, **When** abre cada tela do sistema, **Then** todas carregam.
2. **Given** um colaborador comum, **When** abre o endereço de uma tela de gestão, **Then** volta ao Início com o aviso "Acesso restrito ao seu perfil".
3. **Given** uma funcionalidade desligada para o perfil, **When** o colaborador tenta abri-la, **Then** ela não aparece no menu e o endereço devolve ao Início com "funcionalidade desativada"; **When** o ADMIN a religa, **Then** volta a aparecer.

---

### User Story 4 - Conteúdo institucional (Priority: P2)

Quem rodar a parte 4 confirma mural e detalhe de avisos (marcar como lido), lista e detalhe de eventos (inscrever e cancelar inscrição), documentos, FAQ (busca), diretório e ramais agrupados por setor e aniversariantes.

**Why this priority**: é o uso diário de quase todos os colaboradores.

**Independent Test**: rodar só a parte 4 com um colaborador comum.

**Acceptance Scenarios**:

1. **Given** um aviso não lido, **When** o colaborador abre o detalhe, **Then** ele passa a constar como lido no mural.
2. **Given** um evento com inscrição pela Intranet, **When** o colaborador se inscreve e depois cancela, **Then** cada ação é confirmada e o estado do botão acompanha.
3. **Given** o FAQ, **When** a pessoa busca um termo, **Then** só as perguntas relacionadas aparecem.
4. **Given** o diretório, **When** abre, **Then** os ramais aparecem agrupados por setor.

---

### User Story 5 - Área pessoal (Priority: P2)

Quem rodar a parte 5 confirma perfil, troca de tema (claro/escuro), agenda (criar, editar, concluir, excluir tarefa), Meu painel (checkbox da agenda e contagens de pendências) e notificações no sino.

**Why this priority**: o checkbox do painel é a mudança do branch FX/bugs_visuais.

**Independent Test**: rodar só a parte 5 com um colaborador comum.

**Acceptance Scenarios**:

1. **Given** uma tarefa criada na agenda, **When** o colaborador a marca no Meu painel, **Then** ela aparece riscada, a barra de progresso e a frase de pendências mudam, e a marcação continua depois de recarregar.
2. **Given** a agenda, **When** a tarefa é editada e depois excluída, **Then** a lista mostra a edição e depois deixa de mostrar a tarefa.
3. **Given** a escolha de tema escuro, **When** a pessoa recarrega, **Then** o tema escolhido continua.
4. **Given** um evento novo (por exemplo, inscrição confirmada), **When** o colaborador abre o sino, **Then** vê a notificação e pode marcá-la como lida.

---

### User Story 6 - Chamados (Priority: P2)

Quem rodar a parte 6 confirma "Fazer chamado de TI" (sem setor nem responsável), "Reportar evento adverso" (inclusive anônimo), "Meus chamados" com filtros e a fila de atendimento do ADMIN (assumir e mudar status), com o colaborador vendo a mudança.

**Why this priority**: o atendimento de TI foi refeito na última versão.

**Independent Test**: rodar só a parte 6 com um colaborador e o ADMIN.

**Acceptance Scenarios**:

1. **Given** o colaborador, **When** abre um chamado de TI, **Then** ele aparece em "Meus chamados" como Aberto e na fila do ADMIN.
2. **Given** o chamado na fila, **When** o ADMIN o assume e muda o status, **Then** o colaborador vê o novo status.
3. **Given** um evento adverso anônimo, **When** é enviado, **Then** não aparece em "Meus chamados" do autor.
4. **Given** campos obrigatórios vazios ou curtos, **When** a pessoa envia, **Then** o formulário é barrado com mensagem.

---

### User Story 7 - Administração (Priority: P3)

Quem rodar a parte 7 confirma as telas de gestão: usuários (criar, editar, redefinir senha, desativar e reativar), setores (criar e editar com ramal), editor de acessos por perfil, funcionalidades, notícias, eventos, FAQ, documentos, validades, indicadores e auditoria.

**Why this priority**: usado por poucas pessoas, mas um erro aqui afeta todos.

**Independent Test**: rodar só a parte 7 com o ADMIN.

**Acceptance Scenarios**:

1. **Given** o ADMIN, **When** cria, edita, desativa e reativa um usuário, **Then** cada ação aparece na lista com o selo certo.
2. **Given** o ADMIN, **When** cria e publica um aviso, um evento e uma pergunta de FAQ, **Then** o conteúdo aparece para o colaborador.
3. **Given** um setor, **When** o ramal não tem só números de 3 a 6 dígitos, **Then** é barrado.
4. **Given** as telas de indicadores e auditoria, **When** o ADMIN as abre, **Then** os dados carregam e a auditoria registra as ações feitas nesta parte.

---

### User Story 8 - Qualidade transversal (Priority: P3)

Quem rodar a parte 8 confirma, em todas as telas e nos dois perfis: nenhum erro de script, nenhuma falha 5xx do servidor, nenhum texto quebrado ("undefined", "NaN", "[object Object]"); no celular, nenhuma rolagem horizontal; acessibilidade básica (campos com rótulo, painel lateral recebe o foco e fecha com Esc devolvendo o foco); tema escuro legível.

**Why this priority**: pega regressões que as outras partes não olham.

**Independent Test**: rodar só a parte 8.

**Acceptance Scenarios**:

1. **Given** cada tela, **When** abre em desktop e celular, **Then** não há erro de script, 5xx nem texto quebrado, e no celular não há rolagem horizontal.
2. **Given** um painel lateral aberto, **When** a pessoa aperta Esc, **Then** ele fecha e o foco volta ao botão que o abriu.
3. **Given** cada formulário, **When** examinado, **Then** todo campo visível tem nome acessível.
4. **Given** o tema escuro, **When** cada tela abre, **Then** o texto principal tem contraste legível com o fundo.

---

### Edge Cases

- A suíte roda duas vezes seguidas no mesmo banco: cada parte cria os próprios dados com nomes únicos e não depende do que outra parte deixou.
- O servidor demora a responder: as esperas são por estado da tela, não por tempo fixo.
- O banco de teste está vazio ou o servidor não está no ar: a suíte para logo no começo com mensagem clara, sem dezenas de falhas em cascata.
- Avisos (toast) somem sozinhos: a suíte lê o aviso enquanto está visível.
- Envio de e-mail não está configurado no ambiente local: a recuperação de senha usa o link gerado pelo servidor de teste, sem caixa de e-mail real.
- Uma tela tem conteúdo diferente no celular (menu escondido): as ações usam o caminho que a pessoa usaria naquele tamanho.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A suíte MUST ser dividida nas 8 partes acima, e cada parte MUST poder rodar sozinha.
- **FR-002**: A suíte MUST rodar contra o servidor real local com banco descartável populado pelos dados de demonstração, nunca contra produção.
- **FR-003**: Cada parte MUST criar os próprios usuários e dados de teste com identificadores únicos, sem depender da ordem de execução.
- **FR-004**: A suíte MUST cobrir todos os cenários de aceitação das histórias 1 a 8.
- **FR-005**: Em toda tela visitada, a suíte MUST registrar erros de script, erros no console, respostas 5xx do servidor e textos quebrados.
- **FR-006**: A suíte MUST verificar as telas em tamanho de computador e de celular.
- **FR-007**: A suíte MUST verificar as regras de senha forte com o mesmo conjunto de exemplos no navegador e no servidor e acusar qualquer divergência.
- **FR-008**: A suíte MUST gerar, por parte, um relatório com o que passou e o que falhou, e uma captura de tela de cada falha e de cada tela visitada.
- **FR-009**: Credenciais MUST ser lidas da configuração local, nunca escritas no código nem nos relatórios.
- **FR-010**: Todo defeito encontrado MUST ser registrado num documento de defeitos da feature com: parte, passos para reproduzir, resultado esperado, resultado obtido, severidade e captura de tela.
- **FR-011**: A suíte MUST distinguir falha do produto de falha do próprio teste (instabilidade), e uma falha só vira defeito depois de reproduzida uma segunda vez.
- **FR-012**: Um README MUST explicar como preparar o ambiente, rodar uma parte, rodar tudo e onde ficam relatórios e capturas.

### Key Entities

- **Parte**: grupo de testes de uma área (1 a 8), com nome, cenários e relatório próprios.
- **Cenário**: verificação com passos, resultado esperado e veredito (passou, falhou ou instável).
- **Defeito**: problema reproduzido do produto, com parte, severidade (crítica, alta, média, baixa), passos, esperado, obtido e evidência.
- **Usuário de teste**: conta criada pela parte (ADMIN do seed ou colaborador de demonstração com senha definida pelo teste).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% dos cenários de aceitação das 8 partes têm pelo menos uma verificação automatizada.
- **SC-002**: Qualquer parte roda sozinha em menos de 5 minutos, e a suíte inteira em menos de 20 minutos numa máquina de desenvolvimento.
- **SC-003**: Rodando a suíte 3 vezes seguidas sem mudar o código, o veredito de cada cenário é o mesmo nas 3 (zero instabilidade).
- **SC-004**: 100% das telas da Intranet são visitadas nos dois perfis aplicáveis e nos dois tamanhos de tela.
- **SC-005**: Todo defeito registrado tem passos que reproduzem o problema numa execução manual.
- **SC-006**: Uma pessoa nova no time prepara o ambiente e roda uma parte seguindo só o README em menos de 15 minutos.

## Assumptions

- A ferramenta é o Playwright, pedido explicitamente; o servidor (Intranet_backend) é usado como está, sem mudanças.
- O ambiente local já tem o PostgreSQL 16 e o Python do backend; o banco de teste é descartável e recriado quando necessário.
- O envio de e-mail não está configurado localmente; o fluxo "Esqueci minha senha" é validado até a resposta do servidor, e o link de redefinição é obtido pelo mecanismo de teste do servidor (se não existir, esse passo é marcado como não coberto e registrado).
- Documentos com arquivo dependem de armazenamento externo não configurado localmente; o upload real fica fora de escopo e só a tela é verificada.
- "Colaborador comum" é um usuário de demonstração sem permissões de gestão; o ADMIN vem do seed.
- Contraste do tema escuro é verificado no texto principal de cada tela, não em toda a página.
- A suíte fica versionada no repositório do frontend (pasta própria), não roda no pipeline de produção, e não substitui os testes do backend.
