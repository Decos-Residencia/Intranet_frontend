# Defeitos encontrados pela suíte E2E (005)

Severidade: crítica (bloqueia uso ou vaza dado) · alta (fluxo principal quebrado) · média (há contorno) · baixa (visual/texto).
Só entra aqui o que foi reproduzido duas vezes e conferido como problema do produto (FR-011).

| ID | Parte | Severidade | Resumo | Status |
|---|---|---|---|---|
| D-001 | 2 | baixa | Refresh token mal formado no navegador mostra "Não foi possível conectar à API" com mensagem técnica em inglês | aberto |
| D-002 | 6 | alta | "Assumir chamado" na fila de atendimento não faz nada: `PagesAdmin.assumirChamado is not a function` | aberto |
| D-003 | 8 | baixa | 9 campos de busca só com placeholder, sem rótulo nem `aria-label` (busca do topo e buscas das listas) | aberto |
| D-004 | 7 | alta | **Backend**: cadastro sem senha e importação por planilha dão erro 500 (~26% por pessoa) desde a regra de senha forte | aberto |
| D-005 | 8 | média | Paginação numerada cria um botão por página e causa rolagem horizontal no celular com listas grandes | aberto |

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
