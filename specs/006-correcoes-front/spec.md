# Feature Specification: Correções do frontend e rodada ampliada de testes

**Feature Branch**: `006-correcoes-front` (frontend, empilhado sobre `005-e2e-playwright-suite`)

**Created**: 2026-12-04

**Status**: Draft

**Atualização 2026-12-04**: a rodada ampliada (US5) já rodou uma vez e achou D-006 a D-012 (registro em `specs/005-e2e-playwright-suite/defeitos.md`); as histórias US6 a US9 e os FR-013 a FR-019 foram acrescentados para corrigi-los.

**Input**: User description: "Correção dos defeitos do FRONTEND encontrados pela suíte E2E (D-001, D-002, D-003, D-005; o D-004 é do backend e fica fora) e nova rodada ampliada de testes para achar outros problemas que o cliente encontraria: Safari/iPhone e Firefox, acessibilidade completa, rede ruim e falhas do servidor, teste exploratório, teste visual e auditoria de desempenho. Defeitos novos vão para o registro; correções desses novos só se forem do frontend."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Atendente assume um chamado de TI (Priority: P1)

Quem atende chamados abre um chamado na fila e clica em "Assumir chamado". O chamado passa a ter essa pessoa como responsável, a tela confirma e a fila mostra o novo responsável. Hoje o botão não faz nada (D-002).

**Why this priority**: é o fluxo novo de atendimento de TI e está quebrado em produção; atinge todo chamado aberto.

**Independent Test**: abrir um chamado como colaborador, assumi-lo como atendente/ADMIN e conferir responsável e mensagem.

**Acceptance Scenarios**:

1. **Given** um chamado sem responsável que a pessoa pode assumir, **When** ela clica em "Assumir chamado", **Then** vê a confirmação, o painel do chamado mostra ela como responsável e o botão some.
2. **Given** a fila aberta, **When** o chamado é assumido, **Then** a fila mostra o responsável sem precisar recarregar a página.
3. **Given** que o servidor recusa (outra pessoa assumiu antes), **When** a pessoa clica, **Then** vê a mensagem do servidor e o chamado continua consistente.

---

### User Story 2 - Listas grandes usáveis no celular (Priority: P2)

No celular, as listas com muitas páginas (usuários, aniversariantes, mural de avisos, diretório, documentos, notificações) mostram a navegação entre páginas sem fazer a tela rolar para o lado (D-005).

**Why this priority**: com o número real de colaboradores, a tela de usuários e o diretório quebram sempre no celular.

**Independent Test**: com 60+ usuários, abrir Usuários em 412 px de largura e navegar até a última página.

**Acceptance Scenarios**:

1. **Given** uma lista com 8 ou mais páginas, **When** aberta em 360–412 px, **Then** não há rolagem horizontal e é possível ir para a anterior, a próxima, a primeira e a última página.
2. **Given** a navegação por páginas, **When** a pessoa muda de página, **Then** sabe em que página está e quantas existem.

---

### User Story 3 - Sessão corrompida não trava a Intranet (Priority: P3)

Se a sessão guardada no navegador estiver corrompida ou num formato antigo, a pessoa vê "Sua sessão expirou" e continua como visitante, como acontece com uma sessão expirada — nunca a tela "Não foi possível conectar à API" com texto técnico (D-001).

**Why this priority**: raro, mas quando acontece a pessoa fica presa numa tela de erro que "Tentar novamente" não resolve.

**Independent Test**: corromper a sessão guardada e recarregar.

**Acceptance Scenarios**:

1. **Given** uma sessão com renovação recusada por formato inválido, **When** a página carrega, **Then** a pessoa vira visitante com o aviso de sessão expirada.
2. **Given** o servidor realmente fora do ar, **When** a página carrega, **Then** a tela de "não foi possível conectar" continua aparecendo (o caso real de conexão não muda).

---

### User Story 4 - Buscas identificadas para leitor de tela (Priority: P3)

Todos os campos de busca têm nome próprio anunciado pelo leitor de tela, mesmo depois que a pessoa começa a digitar (D-003).

**Why this priority**: acessibilidade é regra do projeto (WCAG 2.2 AA); a mudança é pequena.

**Independent Test**: inspecionar o nome acessível dos 9 campos.

**Acceptance Scenarios**:

1. **Given** qualquer campo de busca, **When** o leitor de tela chega nele, **Then** anuncia para que serve a busca (ex.: "Buscar no FAQ").

---

### User Story 5 - Rodada ampliada encontra o que o cliente encontraria (Priority: P2)

O time roda, além da suíte da 005, verificações que imitam situações reais do cliente e registra o que aparecer:

- a Intranet nos motores do Safari (iPhone) e do Firefox;
- varredura completa de acessibilidade em todas as telas, nos dois perfis;
- internet lenta, queda de conexão e servidor com erro ou demorando no meio do uso;
- uso imprevisível (cliques e digitação aleatórios) procurando erros;
- comparação visual das telas com uma referência aprovada;
- auditoria de desempenho e boas práticas das telas principais.

**Why this priority**: as correções acima cobrem só o que já foi achado; a pergunta do responsável é "o que mais o cliente vai encontrar?".

**Independent Test**: cada verificação roda sozinha e gera seu próprio relatório.

**Acceptance Scenarios**:

1. **Given** a suíte da 005, **When** roda no motor do Safari e do Firefox, **Then** os mesmos cenários passam ou a diferença vira defeito registrado.
2. **Given** a varredura de acessibilidade, **When** roda em todas as telas, **Then** toda violação séria ou crítica vira defeito registrado (ou é corrigida, se for do frontend).
3. **Given** a rede lenta ou o servidor falhando no meio de uma ação (salvar, enviar, entrar), **When** a ação acontece, **Then** a pessoa vê mensagem clara, nada fica travado em "Carregando…" e não há erro de script.
4. **Given** 2 000 ações aleatórias por perfil, **When** executadas, **Then** nenhum erro de script ou tela em branco aparece; o que aparecer vira defeito com a sequência que o reproduz.
5. **Given** a referência visual aprovada, **When** uma tela muda, **Then** a diferença é apontada com a imagem.
6. **Given** a auditoria de desempenho, **When** roda nas telas principais, **Then** cada nota abaixo da meta vira defeito ou item de melhoria registrado.

---

### User Story 6 - A Intranet abre mesmo se um serviço externo falhar e abre rápido no celular (Priority: P1)

O visual da Intranet vem do próprio site, não de um serviço externo baixado a cada abertura; assim, se a rede do hospital bloquear ou perder acesso a esse serviço, as telas continuam com o visual correto (D-006). No celular, a primeira abertura fica bem mais rápida (D-007).

**Why this priority**: hoje uma falha fora do hospital deixa **todas** as telas sem estilo para todo mundo; e o celular é o principal acesso de boa parte dos colaboradores.

**Independent Test**: bloquear o serviço externo de estilos e abrir a Intranet; medir a abertura no celular com a auditoria de desempenho.

**Acceptance Scenarios**:

1. **Given** o serviço externo de estilos inacessível, **When** a pessoa abre qualquer tela, **Then** a tela aparece com o visual normal.
2. **Given** um celular em rede móvel lenta, **When** abre o Início pela primeira vez, **Then** a nota de desempenho melhora em relação à medida de 2026-12-04 (51) e a primeira pintura cai pela metade.
3. **Given** a troca da origem do visual, **When** a suíte visual compara as telas, **Then** não há diferença visível fora das áreas mascaradas.

---

### User Story 7 - Cartão de eventos completo no celular (Priority: P2)

No celular, o cartão do carrossel de eventos mostra a data, as etiquetas, o título, as informações e os botões, sem nada cortado (D-008), e o botão flutuante não cobre o botão de pausar (D-012).

**Why this priority**: a data é a informação mais importante de um evento e hoje some em celulares.

**Independent Test**: abrir o Início em 360 e 390 px e verificar que nenhum texto do cartão está escondido.

**Acceptance Scenarios**:

1. **Given** um evento com título longo, local e organização, **When** visto em 360–412 px, **Then** data, etiquetas e todos os textos aparecem inteiros.
2. **Given** o carrossel visível no celular, **When** a pessoa quer pausar, **Then** o botão de pausar está livre para toque.

---

### User Story 8 - Formulários avisam do mesmo jeito em qualquer navegador (Priority: P3)

Em qualquer navegador (inclusive Safari do iPhone), um formulário com texto curto demais avisa antes de enviar, em português claro (D-011).

**Why this priority**: hoje o iPhone mostra o nome interno do campo, sem acento.

**Independent Test**: enviar chamado com descrição curta no Safari/iPhone.

**Acceptance Scenarios**:

1. **Given** a descrição com menos de 10 caracteres, **When** a pessoa envia no Safari, **Then** vê "A descrição precisa de pelo menos 10 caracteres." e nada é enviado.

---

### User Story 9 - Acessibilidade fina (Priority: P3)

Botões e links têm nome acessível que começa pelo texto visível (D-009) e os botões de "mostrar senha" têm área de toque de pelo menos 24 px (D-010).

**Why this priority**: são as duas únicas violações graves da varredura completa de acessibilidade.

**Independent Test**: varredura de acessibilidade sem violações sérias ou críticas.

**Acceptance Scenarios**:

1. **Given** a varredura completa nas telas dos 3 perfis e 2 temas, **When** roda, **Then** 0 violações sérias ou críticas.

---

### Edge Cases

- Dois atendentes clicam em "Assumir" ao mesmo tempo: o segundo vê a mensagem do servidor e o painel mostra o responsável real.
- Lista com exatamente 1 página: sem navegação de páginas; com 2 a 5 páginas: navegação completa sem cortes.
- Celular de 360 px (o menor comum), além de 412 px.
- Sessão corrompida sem nenhum dado de renovação: mesmo comportamento de visitante.
- Testes exploratórios nunca acionam ações destrutivas fora dos dados de teste (desativar o ADMIN, apagar setor com pessoas).
- Diferença visual por data/hora ou conteúdo aleatório não conta como regressão.
- Safari/WebKit sem bibliotecas do sistema no WSL: a verificação é marcada como não executada, com o motivo, sem esconder o resultado.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: "Assumir chamado" MUST atribuir o chamado a quem clicou, confirmar na tela e atualizar o painel e a fila (D-002).
- **FR-002**: Toda navegação por páginas das listas MUST caber em 360 px de largura sem rolagem horizontal, indicando página atual e total, com acesso a anterior/próxima (D-005).
- **FR-003**: Uma renovação de sessão recusada pelo servidor por qualquer motivo do cliente (não só expiração) MUST encerrar a sessão e manter a pessoa como visitante com o aviso de sessão expirada; falha de conexão real MUST continuar mostrando a tela de conexão (D-001).
- **FR-004**: Os 9 campos de busca listados no D-003 MUST ter nome acessível próprio.
- **FR-005**: Cada correção MUST transformar o teste de defeito conhecido correspondente da 005 em teste normal que passa.
- **FR-006**: A suíte MUST rodar também nos motores do Safari e do Firefox, com relatório separado por navegador.
- **FR-007**: A suíte MUST incluir varredura de acessibilidade WCAG 2.2 AA em todas as telas dos dois perfis, classificando por gravidade.
- **FR-008**: A suíte MUST simular rede lenta, sem conexão e falha/demora do servidor durante entrar, salvar e enviar, e verificar mensagem clara, ausência de tela travada e ausência de erro de script.
- **FR-009**: A suíte MUST ter um teste exploratório reproduzível (mesma semente → mesma sequência) que registra erros de script e telas em branco com a sequência de ações.
- **FR-010**: A suíte MUST comparar capturas das telas principais com uma referência aprovada, ignorando regiões de data/hora e conteúdo variável.
- **FR-011**: A suíte MUST gerar auditoria de desempenho, acessibilidade e boas práticas das telas principais, com notas por tela.
- **FR-012**: Todo defeito novo MUST entrar em `specs/005-e2e-playwright-suite/defeitos.md` (continuando a numeração D-006…) com passos, esperado, obtido, severidade e evidência; os de frontend com severidade média ou maior MUST ser corrigidos nesta feature, os de backend só registrados.

- **FR-013**: O visual (CSS) MUST ser servido pelo próprio site, sem depender de serviço externo em tempo de execução, mantendo a aparência atual (D-006).
- **FR-014**: A primeira abertura no celular MUST melhorar: scripts da aplicação sem bloquear a primeira pintura, imagens fora da tela carregadas sob demanda (D-007).
- **FR-015**: O cartão do carrossel de eventos MUST mostrar data, etiquetas, textos e botões inteiros em 360–412 px (D-008).
- **FR-016**: O botão flutuante MUST NOT cobrir controles do carrossel no celular (D-012).
- **FR-017**: Os formulários MUST validar tamanho mínimo e obrigatórios no próprio código antes de enviar, com mensagem em português, independente do navegador (D-011).
- **FR-018**: O nome acessível de links e botões com texto visível MUST começar por esse texto (D-009).
- **FR-019**: Botões só com ícone MUST ter área de toque ≥ 24×24 px (D-010).
- **FR-020**: Tabelas roláveis MUST NOT alargar a página no celular (D-013, achado durante as correções).
- **FR-021**: O nome acessível do sino MUST acompanhar o contador visível em toda atualização (D-014).
- **FR-022**: Texto de estado (regras cumpridas, sucesso) MUST ter contraste ≥ 4,5:1 (D-015).
- **FR-023**: Com "Tamanho do texto" de 125% a 200%, nenhuma tela MUST rolar para o lado em 320–412 px (WCAG 1.4.10, D-017).

### Key Entities

- **Defeito**: o mesmo registro da 005 (ID, parte, severidade, passos, esperado, obtido, evidência, status), agora com o campo **camada** (frontend/backend) e **navegador** quando específico.
- **Referência visual**: captura aprovada de uma tela, num tamanho e tema, usada na comparação.
- **Sequência exploratória**: semente + lista de ações, suficiente para repetir um erro achado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Os 14 defeitos de frontend (D-001 a D-003, D-005 a D-015) aparecem como corrigidos, e a suíte da 005 termina com 0 falhas e 0 defeitos conhecidos de frontend.
- **SC-002**: Um atendente assume um chamado em 1 clique e vê o resultado em menos de 2 segundos.
- **SC-003**: Nenhuma tela tem rolagem horizontal em 360 px e 412 px, com 100+ usuários cadastrados.
- **SC-004**: A suíte passa nos 3 navegadores (Chrome, Safari, Firefox), ou cada diferença está registrada como defeito.
- **SC-005**: 0 violações de acessibilidade críticas ou sérias nas telas, ou cada uma registrada com motivo.
- **SC-006**: Em rede lenta e com falha do servidor, 100% das ações testadas terminam com mensagem clara em até 25 segundos, sem tela presa.
- **SC-007**: 2 000 ações exploratórias por perfil sem erro de script não registrado.
- **SC-009**: Com o serviço externo de estilos bloqueado, 100% das telas abrem com o visual normal.
- **SC-010**: Nenhum texto escondido por falta de espaço em 360, 390 e 412 px (verificação automática de conteúdo cortado).
- **SC-011**: Com texto em 200%, 0 telas com rolagem horizontal em 320 e 412 px, nos perfis ADMIN e colaborador.
- **SC-008**: Telas principais com nota de acessibilidade e boas práticas ≥ 90 na auditoria de desempenho, ou o motivo registrado.

## Assumptions

- O D-004 (backend) não é corrigido aqui: os testes dele continuam como defeito conhecido.
- A suíte continua no Playwright da 005 (Python); axe-core e a auditoria de desempenho (Lighthouse) rodam a partir dela ou ao lado, sem mudar o produto.
- O motor do Safari é o WebKit do Playwright; se faltar biblioteca do sistema no WSL e não houver como instalar sem administrador, a execução fica registrada como bloqueada.
- A referência visual é aprovada pelo responsável na primeira execução desta feature.
- "Meta" de desempenho = recomendações padrão da auditoria (≥ 90); desempenho em rede local não representa produção e é tratado como indicativo.
- Nenhum commit sem aprovação do responsável; PR empilhado sobre a 005.
