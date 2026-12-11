# Defeitos encontrados pela suíte E2E (005)

Camada: todos os defeitos são do **frontend**, exceto o D-004 (backend). Rodada ampliada (spec 006, 2026-12-04): Chrome, Firefox, Safari/iPhone (WebKit), axe-core, rede ruim, exploratório, visual e Lighthouse.

Severidade: crítica (bloqueia uso ou vaza dado) · alta (fluxo principal quebrado) · média (há contorno) · baixa (visual/texto).
Só entra aqui o que foi reproduzido duas vezes e conferido como problema do produto (FR-011).

| ID | Parte | Severidade | Resumo | Status |
|---|---|---|---|---|
| D-001 | 2 | baixa | Refresh token mal formado no navegador mostra "Não foi possível conectar à API" com mensagem técnica em inglês | corrigido (006) |
| D-002 | 6 | alta | "Assumir chamado" na fila de atendimento não faz nada: `PagesAdmin.assumirChamado is not a function` | corrigido (006) |
| D-003 | 8 | baixa | 9 campos de busca só com placeholder, sem rótulo nem `aria-label` (busca do topo e buscas das listas) | corrigido (006) |
| D-004 | 7 | alta | **Backend**: cadastro sem senha e importação por planilha dão erro 500 (~26% por pessoa) desde a regra de senha forte | aberto |
| D-005 | 8 | média | Paginação numerada cria um botão por página e causa rolagem horizontal no celular com listas grandes | corrigido (006) |
| D-006 | 10 | alta | Toda a interface depende da CDN do Tailwind: se ela falhar ou for bloqueada, a Intranet abre sem estilo (ícones de 364 px) | corrigido (006) |
| D-007 | 10 | média | Desempenho no celular: Lighthouse 43–58, primeira pintura ~8 s; 157 arquivos e ~32 s para abrir em 3G | parcialmente corrigido (006): 1ª pintura 2,3 s, Lighthouse 64–95; em 3G ainda 32 s |
| D-008 | 12 | média | Cartão do carrossel de eventos corta o topo no celular: data e etiquetas (EVENTO/NOVO) somem | corrigido (006) |
| D-009 | 9 | baixa | Nome acessível diferente do texto visível (link do perfil no topo, "Editar acesso" dos perfis) | corrigido (006) |
| D-010 | 9 | baixa | Botões "mostrar senha" de Trocar senha menores que 24 px | corrigido (006) |
| D-011 | 2/6 (Safari) | baixa | No Safari, formulário com texto curto é enviado e volta mensagem técnica ("descricao deve ter pelo menos 10 caracteres.") | corrigido (006) |
| D-012 | 12 | baixa | Botão flutuante do assistente cobre o botão de pausar do carrossel no celular | corrigido (006) |
| D-013 | 8 | média | Tabela rolável do Controle de acesso estica a página 529 px no celular (texto "Ações" só para leitor de tela escapa do corte) | corrigido (006) |
| D-014 | 5 | baixa | Rótulo do sino para leitor de tela não acompanha o número quando só o contador muda | corrigido (006) |
| D-015 | 9 | baixa | Regras de senha cumpridas em verde com contraste 3,3:1 (abaixo de 4,5:1) | corrigido (006) |
| D-016 | 2 (Firefox) | baixa | Aviso "Sua sessão expirou" é trocado na hora por "Essa área é para colaboradores" | corrigido (006) |
| D-017 | 11 → 8 | média | Texto ampliado (125–200%) faz a tela rolar para o lado no celular | corrigido (006) |
| D-018 | 12 | baixa | Campo de busca passa da borda da caixa (largura varia com a fonte) | corrigido (006) |
| D-019 | 12 (Safari) | baixa | Na Agenda, o formulário desce 8 px em dias com nome longo (contador vazio quebra de linha) | corrigido (006) |

<!-- Detalhe de cada defeito abaixo: passos, esperado, obtido, evidência. -->

## D-001 — Refresh token mal formado vira "Não foi possível conectar à API"

- **Parte / cenário**: 2 · `test_refresh_mal_formado_volta_a_visitante` (xfail estrito)
- **Severidade**: baixa — só acontece se o valor salvo no navegador estiver corrompido; token revogado ou expirado (401) funciona bem.
- **Passos**:
  1. Entrar com qualquer usuário.
  2. No DevTools, em `localStorage["decos_intranet_session"]`, trocar `accessToken` por `x.y.z`, `refreshToken` por `invalido` e `accessExpiresAt` por `0`.
  3. Recarregar a página.
- **Esperado**: igual ao refresh revogado — aviso "Sua sessão expirou" e a pessoa continua como visitante no Início.
- **Obtido**: tela "Não foi possível conectar à API" com o texto do servidor em inglês ("refresh_token Value should have at least 32 items after validation, not 8.") e o botão "Tentar novamente", que repete o erro. `POST /auth/refresh` responde **422** e o front só trata **401** como sessão encerrada.
- **Evidência**: [evidencias/D-001.png](evidencias/D-001.png)
- **Causa**: na inicialização (`src/app/store.js:187`) só `err.status === 401` limpa a sessão; o 422 do `/auth/refresh` cai no `else` e vira `state.loadError` (tela de "sem conexão").
- **Sugestão**: em `refreshSession()` (`src/services/api.js:140`), converter qualquer 4xx do `/auth/refresh` em `ApiError(..., 401)`, para todo o app tratar como sessão encerrada.

## D-002 — "Assumir chamado" quebra com erro de JavaScript

- **Parte / cenário**: 6 · `test_admin_assume_chamado` (xfail estrito)
- **Severidade**: alta — o botão do fluxo novo de atendimento de TI (PR #24) não funciona; o chamado continua sem responsável. Contorno: o ADMIN ainda muda status e responde pelo formulário.
- **Passos**:
  1. Como colaborador, abrir "Fazer chamado de TI" e enviar.
  2. Como ADMIN (ou atendente de TI), abrir Administração > Atendimento de chamados e clicar em "Abrir" no chamado.
  3. No painel, clicar em "Assumir chamado".
- **Esperado**: `POST /chamados/{id}/assumir`, o chamado passa a ter o usuário como responsável e o painel atualiza.
- **Obtido**: nada acontece na tela; o console mostra `TypeError: PagesAdmin.assumirChamado is not a function`; nenhuma requisição é enviada.
- **Causa**: `src/app/actions.js:165` chama `PagesAdmin.assumirChamado`, mas `src/pages/admin/chamados/lista.js:194` só exporta `adminChamados, abrirChamado, submitChamadoAdmin, chamadoDireto`; a função nunca foi escrita. `Services.chamados.assumir` (`src/services/chamados.service.js:35`) existe e não é usado. Veio no commit `745677e` (já na `main`).
- **Evidência**: [evidencias/D-002.png](evidencias/D-002.png)
- **Sugestão**: criar `assumirChamado(id)` em `lista.js` (chama `Services.chamados.assumir`, mostra toast, reabre o chamado e recarrega a fila) e exportá-la.

## D-003 — Campos de busca sem rótulo (só placeholder)

- **Parte / cenário**: 8 · `test_buscas_tem_rotulo` (xfail estrito)
- **Severidade**: baixa — o navegador usa o placeholder como nome de último recurso, então o leitor de tela ainda anuncia algo; mas o texto some ao digitar, não há rótulo visível nem programático, e a regra do projeto é WCAG 2.2 AA (3.3.2 Rótulos ou instruções; técnicas H44/ARIA14).
- **Campos**: busca do topo (`src/shared/layout/topbar.js:25`, em todas as telas logadas); `#faq-busca` (`src/pages/faq/faq.js`), `#us-busca` (usuários), `#ch-busca` (chamados), `#ev-busca` (eventos), `#not-busca` (notícias), `#doc-busca` (documentos), `#faq-adm-busca` (FAQ admin), `#audit-busca` (auditoria).
- **Passos**: abrir qualquer uma dessas telas e inspecionar o campo: não há `<label for>`, `aria-label` nem `aria-labelledby`.
- **Esperado**: nome acessível próprio (ex.: `aria-label="Buscar no FAQ"`), como já faz `#dir-busca` no Diretório.
- **Obtido**: só `placeholder`.
- **Sugestão**: acrescentar `aria-label` a cada um (mudança de uma linha por campo).

## D-004 — Backend: senha escondida gerada viola a senha forte (cadastro e importação dão 500)

- **Parte / cenário**: 7 · `test_cadastro_sem_senha_nunca_falha` e `test_importacao_de_planilha_grava` (xfail estrito); aparece também, de forma intermitente, em `test_usuario_criar_editar_desativar_reativar` (cadastro pela tela).
- **Severidade**: alta — a importação por planilha falha quase sempre (3 de 3 planilhas de 8 pessoas deram 500) e ~1 em cada 4 cadastros pela tela falha. Na tela aparece só um erro genérico; no console, como o 500 sai sem cabeçalho CORS, "blocked by CORS policy".
- **Passos**:
  1. Como ADMIN, Administração > Usuários > Novo Usuário, preencher nome, e-mail, setor e cargo, "Cadastrar usuário". Repetir algumas vezes.
  2. Ou importar uma planilha CSV com 8 pessoas (`simular=false`).
- **Esperado**: cadastro criado (201) e convite de ativação; importação grava todas as linhas.
- **Obtido**: `POST /auth/register` ou `POST /usuarios/importacao` → **500** `ValueError: A senha deve conter um caractere especial` (log da API).
- **Causa**: o commit `52da79d` (`validate_password` exige maiúscula, minúscula, número e especial) passou a valer dentro de `hash_password`. As senhas "que ninguém conhece" são `secrets.token_urlsafe(32)`, cujo único especial possível é `_` ou `-`; em 26,1% dos casos (medido em 20 000 sorteios) não há nenhum. Pontos afetados no `Intranet_backend`:
  - `app/services/auth.py:60` — cadastro pelo ADMIN sem senha;
  - `app/services/importacao_usuarios.py:111` — `_senha_inutilizavel()`;
  - `app/core/security.py:51` — `dummy_password_hash()` (login com e-mail inexistente: o primeiro pode dar 500 até o cache ser preenchido).
  O `seed_demo.py:134` já contorna com `token_urlsafe(24) + "aA1!"`.
- **Sugestão**: as senhas internas não deveriam passar pela regra de quem digita. Ex.: `hash_password(senha, validar=False)` para senhas geradas, ou um gerador único `senha_inutilizavel()` que sempre cumpra a regra (como o seed faz), usado nos três pontos. Precisa de teste unitário no backend.

## D-005 — Paginação numerada estoura a largura no celular

- **Parte / cenário**: 8 · `test_paginacao_cabe_no_celular` (xfail estrito); apareceu em `test_todas_as_telas_sem_erro[admin-celular]` depois que o banco de teste passou de ~56 usuários.
- **Severidade**: média — a página inteira rola na horizontal no celular (70–158 px a mais em 412 px); dá para rolar até os botões, mas o layout quebra. Com o número real de colaboradores do hospital, acontece sempre.
- **Passos**:
  1. Ter 60 ou mais usuários ativos (a lista mostra 8 por página → 8+ páginas).
  2. Abrir Administração > Usuários com a tela em 412 px de largura.
- **Esperado**: a barra de páginas cabe na tela (quebra linha ou mostra "1 … 4 5 6 … 12").
- **Obtido**: "Anterior 1 2 3 4 5 6 7 8 9 Próximo" numa linha só, 554 px de largura.
- **Causa**: `wireList` (`src/shared/lib/listas.js:50-52`) cria um botão por página, sem limite; o contêiner (`#us-pager`, `div.flex.gap-1.5`) não tem `flex-wrap`. Afeta todas as telas que usam `wireList` com paginação: usuários, aniversariantes do mês, mural de avisos, diretório (pessoas), central de documentos e notificações. As listas paginadas pelo servidor (chamados, eventos, notícias, auditoria…) já usam o formato compacto "Anterior 3 / 12 Próximo".
- **Evidência**: [evidencias/D-005.png](evidencias/D-005.png)
- **Sugestão**: usar no `wireList` o mesmo formato compacto das listas do servidor, ou janela de páginas com reticências, e `flex-wrap` no contêiner.

## D-006 — Interface depende da CDN do Tailwind em tempo de execução

- **Parte / cenário**: 10 · `test_estilos_externos_fora_do_ar`. Achado ao rodar no Safari/iPhone: sem a CDN, a tela abriu quebrada.
- **Severidade**: alta — se `cdn.tailwindcss.com` estiver fora do ar, lenta ou bloqueada (firewall/proxy do hospital, rede instável), **todas as telas** abrem sem estilo: ícones enormes, botões como links, menu sumido. O próprio Tailwind avisa no console: "cdn.tailwindcss.com should not be used in production".
- **Passos**: bloquear `cdn.tailwindcss.com` (DevTools > Network request blocking) e abrir a Intranet.
- **Esperado**: a Intranet funciona com o estilo vindo do próprio site.
- **Obtido**: tela sem estilo (ver evidência; ícone de calendário com 364 px).
- **Causa**: `index.html:50` carrega `https://cdn.tailwindcss.com/3.4.16`, que gera o CSS no navegador do cliente a cada abertura.
- **Evidência**: [evidencias/D-006.png](evidencias/D-006.png)
- **Sugestão**: gerar o CSS do Tailwind uma vez (CLI do Tailwind 3.4.16 com a mesma configuração do `index.html`) e servir um arquivo `.css` estático do próprio site; resolve também boa parte do D-007.

## D-007 — Abertura lenta no celular

- **Parte / cenário**: 10 · `test_rede_lenta_3g`; Lighthouse (modo celular) nas telas públicas e logadas.
- **Severidade**: média — indicativo: medido em servidor local sem compressão nem HTTP/2 (a Vercel tem os dois), mas os pontos abaixo valem em produção.
- **Medido**: Lighthouse desempenho 51 (Início visitante), 57 (Avisos/Eventos), 58 (FAQ), 43 (Meu painel); primeira pintura ~8 s; tempo de bloqueio 310–580 ms. Em 3G simulado (400 kbit/s, 400 ms), 32 s até a Intranet ficar pronta. Acessibilidade 98–100, boas práticas 100, SEO 100.
- **Causa**: (1) 157 requisições: cada arquivo JS é um `<script>` separado e todo o código de administração é baixado até por visitantes; (2) o runtime do Tailwind (D-006) bloqueia a renderização e gera CSS no cliente; (3) fotos de 105–132 KB sem `loading="lazy"`/tamanhos responsivos.
- **Sugestão**: CSS estático (D-006), `defer` nos scripts da aplicação, `loading="lazy"` e versões menores das fotos; empacotar os scripts fica para uma decisão de arquitetura.

## D-008 — Carrossel de eventos corta o topo do cartão no celular

- **Parte / cenário**: 12 · `test_nada_cortado[colaborador-celular]`/`[visitante-celular]`; visto primeiro no Safari/iPhone e confirmado no Chrome em 390 px.
- **Severidade**: média — a **data do evento** ("06 DEZ") e as etiquetas EVENTO/NOVO ficam escondidas acima do cartão.
- **Passos**: abrir o Início com 390 px de largura (iPhone) e olhar o cartão de "Eventos disponíveis".
- **Esperado**: o cartão cresce para caber data, etiquetas, título, informações e botões.
- **Obtido**: o cartão tem altura fixa de 320 px e a legenda (título, data/local, organização, vagas e dois botões empilhados) passa disso: ela cresce para cima, cobre a data e é cortada no topo.
- **Causa**: `src/styles/pages/dashboard.css:132` (`.ev-slide{height:clamp(320px,35vw,440px)}`) e `:152` (`height:320px` até 640 px) com a legenda `position:absolute; inset:auto 0 0` (`:142`) dentro de `.ev-carrossel{overflow:hidden}` (`:90`). As regras antigas do início do arquivo (`min-height:20rem`, `align-items:flex-end`) são sobrescritas por essas.
- **Evidência**: [evidencias/D-008.png](evidencias/D-008.png)

## D-009 — Nome acessível não contém o texto visível (WCAG 2.5.3)

- **Parte / cenário**: 9 · `test_axe_sem_violacoes_graves` (regra axe `label-content-name-mismatch`, séria) em todas as telas logadas.
- **Severidade**: baixa — quem usa comando de voz ("clicar em Editar acesso") pode não acionar o botão.
- **Onde**: link do perfil no topo (`src/shared/layout/topbar.js:34`: `aria-label="Meu perfil: <nome>, perfil de acesso <perfil>"` sem o cargo que aparece na tela); botões "Editar acesso" de Controle de acesso (`src/pages/admin/acessos/acessos.js:241`: `aria-label="Editar o acesso do perfil …"`).
- **Sugestão**: o `aria-label` deve começar com o texto visível (ex.: "Editar acesso do perfil Colaborador"; "<nome>, <cargo>, <perfil> — meu perfil").

## D-010 — Botões "mostrar senha" pequenos demais (WCAG 2.5.8)

- **Parte / cenário**: 9 · regra axe `target-size` (séria) em `#/trocar-senha`.
- **Severidade**: baixa.
- **Onde**: `src/pages/trocar-senha/trocar-senha.js:20` — botão só com o ícone de 20 px, sem padding; em `redefinir-senha.js` o mesmo botão tem `p-1.5` e passa.
- **Sugestão**: usar o mesmo padding (`right-1.5 p-1.5`) da tela de redefinir senha.

## D-011 — Safari envia formulário com texto curto e mostra mensagem técnica

- **Parte / cenário**: 6 · `test_formulario_de_chamado_barra_campos_invalidos` falha só no WebKit (Safari/iPhone).
- **Severidade**: baixa — o chamado não é criado (o servidor recusa), mas a pessoa lê "descricao deve ter pelo menos 10 caracteres." (nome interno, sem acento).
- **Passos**: no iPhone, "Fazer chamado de TI" com descrição "curta" e enviar.
- **Esperado**: o formulário avisa antes de enviar, como no Chrome e no Firefox ("A descrição precisa de pelo menos 10 caracteres").
- **Obtido**: `POST /chamados` → 422 e o aviso técnico do servidor.
- **Causa**: o front confia só em `minlength` do HTML, que o Safari não aplica ao `<textarea>` preenchido; não há checagem no `submit`.
- **Evidência**: [evidencias/D-011.png](evidencias/D-011.png)

## D-012 — Botão flutuante cobre o "pausar" do carrossel no celular

- **Parte / cenário**: medido em 390 px (Chrome e Safari) ao rolar até o carrossel.
- **Severidade**: baixa — o botão de pausar a rotação automática (exigido pela WCAG 2.2.2) fica embaixo do botão flutuante do assistente.
- **Sugestão**: reservar espaço à direita dos controles do carrossel no celular ou subir o botão flutuante quando o carrossel estiver visível.

## D-013 — Tabela rolável estica a página no celular

- **Parte / cenário**: 8 · `test_todas_as_telas_sem_erro[admin-celular]` (`#/admin/acessos`: 529 px de rolagem horizontal).
- **Severidade**: média — a tela inteira rola para o lado no celular.
- **Causa**: o `<span class="sr-only">Ações</span>` do cabeçalho é `position:absolute`; a área rolável (`div.card.overflow-x-auto`) não era `position:relative`, então o texto oculto escapava do corte e alargava o documento. Vale para qualquer tabela rolável com texto `sr-only`.
- **Correção**: `src/styles/components/tabelas.css` — `.content .overflow-x-auto:has(> table){ position:relative; }`.

## D-014 — Rótulo do sino desatualizado para leitor de tela

- **Parte / cenário**: 5 · `test_rotulo_do_sino_acompanha_o_contador` (achado lendo o código ao corrigir o D-009; teste escrito antes da correção e reproduzido: sino mostrava "1" e o rótulo dizia só "Notificações").
- **Severidade**: baixa.
- **Causa**: `atualizarSino()` (`src/app/store.js`) trocava o número e o `title`, mas não o `aria-label` (ao se inscrever num evento ou marcar uma notificação como lida).
- **Correção**: `UI.sinoRotulo()` (`src/shared/layout/topbar.js`) usada no topo e no `atualizarSino()`.

## D-015 — Verde de "regra cumprida" com contraste baixo

- **Parte / cenário**: 9 · axe `color-contrast` em `#/trocar-senha`.
- **Severidade**: baixa — `text-green-600` (#16a34a) sobre branco ≈ 3,3:1 em texto pequeno.
- **Correção**: `text-green-700` (≈ 5:1) nas listas de regras de senha (painel do ADMIN, trocar senha, redefinir senha), no aviso de vagas do evento e na mensagem de envio de documento.

## D-016 — Aviso de sessão expirada some na hora

- **Parte / cenário**: 2 · `test_refresh_token_renova_sessao` — instável só no Firefox; reproduzido 2× e conferido no código.
- **Severidade**: baixa — quem estava numa tela privada quando a sessão expirou lê só "Essa área é para colaboradores" e não entende por que saiu.
- **Causa**: `expireSession()` mostra "Sua sessão expirou…" e, em seguida, o roteador manda o visitante para o Início com `guardarDestino()`, cujo aviso substitui o anterior (`src/app/store.js`). No Chromium a ordem dos eventos escondia o problema.
- **Correção**: `guardarDestino()` não mostra o aviso de área restrita até 4 s depois de a sessão expirar; o teste confere que o aviso de sessão expirada continua na tela.

## D-017 — Texto ampliado faz a tela rolar para o lado no celular

- **Parte / cenário**: 11 · o exploratório do ADMIN ligou "Tamanho do texto: 200%" em Configurações e, na rodada seguinte, as telas do ADMIN no celular passaram a rolar para o lado (parte 8). Medido depois em 29 telas × 125/150/175/200% × 320/360/412 px.
- **Severidade**: média — atinge justamente quem tem baixa visão (WCAG 1.4.10 Reflow): a 125% já sobram 7–20 px em 360 px; a 200%, até 251 px (Perfil, Avisos, Eventos, Documentos, FAQ, Diretório, Aniversariantes, Vagas e as listas do ADMIN).
- **Passos**: Configurações → Tamanho do texto 150% ou mais → abrir Avisos num celular (360–412 px) → a página rola para o lado e o título do topo vira uma letra só.
- **Causa**: o tamanho do texto aumenta o `rem` da página inteira; larguras fixas em `rem` (buscas `w-48`…`w-64`, mini calendário com 7 × 2rem, selects com opções longas) e linhas flex sem quebra (abas, filtros, grupos de botões) passam da largura da tela.
- **Correção**: `src/styles/base/acessibilidade.css` — com texto ampliado, larguras fixas viram limite máximo, linhas de filtros/abas/cabeçalhos quebram, itens flex/grid podem encolher, palavras longas quebram, o mini calendário usa colunas flexíveis e, no celular a 175–200%, o título do topo fica só para leitor de tela. Teste `test_texto_ampliado_sem_rolagem_lateral` (parte 8: 200%, 320 e 412 px, ADMIN e colaborador).

## D-018 — Campo de busca passa da borda da caixa

- **Parte / cenário**: 12 · `test_css_estatico_igual_a_cdn` instável (larguras 158 × 171 px alternando entre as páginas).
- **Severidade**: baixa — invisível (o campo é transparente), mas o texto digitado pode correr por baixo da borda arredondada e a largura varia com o carregamento da fonte.
- **Causa**: nas buscas de largura fixa (`.search-box w-48`…`w-64`), o `<input>` é item flex com `min-width:auto` e não encolhe abaixo da largura natural (~20 caracteres).
- **Correção**: `.search-box input{ min-width:0; }` em `src/styles/layout/topbar.css`; a comparação passou 3× seguidas sem nova tentativa.

## D-019 — Espaço da Agenda muda conforme o dia

- **Parte / cenário**: 12 · `test_igual_a_referencia[colaborador-#/agenda-celular-*]` no WebKit, rodada de 2026-12-10.
- **Severidade**: baixa — o formulário de nova tarefa desce 8 px em dias como "Hoje · Quinta-feira, 10 de dezembro" e volta em dias de nome curto.
- **Causa**: no cabeçalho do dia (`flex flex-wrap gap-2`), o contador `#ag-progresso` vazio quebra para a segunda linha quando o título é longo; vazio, ele não tem altura, mas o espaço entre linhas do `gap` (8 px) continua.
- **Correção**: `gap-x-2` (só espaço entre colunas) em `src/pages/agenda/agenda.js`; o contador continua no DOM, para o leitor de tela anunciar o progresso. O teste visual passa a mascarar a data de hoje (`#ag-titulo`, `#ag-data`).

## Correções da spec 006 (2026-12-04)

Os defeitos de frontend D-001 a D-003, D-005, D-006 e D-008 a D-019 foram corrigidos; o D-007 foi corrigido em parte no branch `006-correcoes-front`; cada teste `xfail` virou teste normal. **D-004 (backend) continua aberto** — fora do escopo do frontend por decisão do responsável. Sobre o D-007: primeira pintura no celular caiu de ~8 s para ~2,3 s e o Lighthouse (celular) subiu de 43–58 para 82–100 em desempenho (medição final; 98–100 em acessibilidade, boas práticas e SEO); o restante depende de empacotar os 106 scripts, o que exige uma etapa de build (recomendação, decisão de arquitetura).
