# Research: Correções do frontend e rodada ampliada

## R1. Tirar a CDN do Tailwind sem mudar a aparência (D-006, D-007)

- **Decision**: gerar o CSS com a CLI oficial `tailwindcss@3.4.16` (mesma versão da CDN), `content: ["./index.html", "./src/**/*.js"]`, mesma `theme.extend` e `darkMode: 'class'`; arquivo minificado versionado em `assets/css/tailwind.css`, regenerado por `scripts/gerar-css.sh`.
- **Rationale**: o site não tem etapa de build na Vercel; versionar o CSS gerado mantém o deploy como está. Não há `@apply` nem `<style type="text/tailwindcss">`, e nenhuma classe do Tailwind é montada por interpolação (`bg-${...}`) no código (busca em `src/`), então a varredura de conteúdo da CLI acha todas as classes.
- **Prova**: script de equivalência abre as 35 telas (3 perfis, desktop/celular, claro/escuro) com a CDN e com o CSS estático e compara o estilo calculado (cor, fundo, tamanho, margem, padding, display, posição, fonte, borda, sombra) de todos os elementos; qualquer diferença bloqueia a troca.
- **Alternatives**: manter a CDN e só pré-conectar (não resolve o bloqueio); Tailwind 4 (muda sintaxe e saída); build na Vercel (muda o deploy, decisão de arquitetura).

## R2. Desempenho (D-007)

- **Decision**: além do CSS estático, `loading="lazy"` e `decoding="async"` nas fotos de avisos/eventos e no carrossel (exceto a primeira foto visível), `fetchpriority="high"` na imagem principal do Início. Empacotar os 107 scripts fica **fora** (exige etapa de build) e é registrado como recomendação.
- **Rationale**: o Lighthouse aponta o bloqueio de renderização (4,3–6 s) como maior custo; o runtime do Tailwind é a maior parte dele. Compressão (1,7 s) é do servidor local de teste; a Vercel já comprime.

## R3. Validação de formulários igual em todos os navegadores (D-011)

- **Decision**: `Lib.validarFormulario(form)` percorre os campos com `required`, `minlength`, `maxlength`, `pattern`, `type=email`; devolve a primeira mensagem em português com o rótulo do campo (texto do `<label for>`), foca o campo e marca `aria-invalid`. É chamado antes de cada envio de formulário de painel (`App.submitPanelForm`).
- **Rationale**: o Safari não aplica `minlength` ao `<textarea>`; a mensagem do servidor usa o nome interno do campo.

## R4. Paginação no celular (D-005)

- **Decision**: formato compacto já usado nas listas paginadas pelo servidor: `« Anterior · página X de Y · Próximo »` com botões de primeira/última quando houver mais de 3 páginas; `flex-wrap`.
- **Rationale**: consistência com as outras listas e largura constante (não cresce com o número de páginas).

## R5. Carrossel no celular (D-008, D-012)

- **Decision**: em até 640 px, `.ev-slide{height:auto; min-height:320px; display:flex; flex-direction:column; justify-content:flex-end}` e `.ev-slide-legenda{position:relative; padding-top:4.5rem}` (espaço para a data no topo); controles à esquerda.
- **Rationale**: a altura passa a vir do conteúdo; a foto continua cobrindo o cartão (`position:absolute; inset:0`).

## R6. WebKit sem sudo (rodada ampliada)

- **Decision**: `e2e/webkit-deps.sh` baixa os pacotes `.deb` necessários com `apt-get download` (e dois do Launchpad que o Ubuntu 24.04 não tem: `libjxl0.8`, `libbacktrace0`), extrai e copia para `minibrowser-*/sys/lib` (pasta que o próprio WebKit do Playwright já põe no `LD_LIBRARY_PATH`); `GIO_EXTRA_MODULES` aponta para o módulo TLS (`glib-networking`), sem o qual o WebKit não abre HTTPS.
- **Rationale**: sem o módulo TLS, a primeira execução mostrou a tela sem estilo — falso alarme de ambiente que só foi desfeito por isso; documentado para ninguém repetir.
