# Data Model: Suíte E2E do frontend

Não há tabelas novas: são as estruturas que a suíte produz e consome.

## Parte

| Campo | Descrição |
|---|---|
| numero | 1 a 8 (marcador `parteN`) |
| nome | Visitante, Autenticação, Permissões, Conteúdo, Área pessoal, Chamados, Administração, Qualidade |
| arquivo | `e2e/tests/test_pN_<nome>.py` |
| relatorio | `relatorios/<execucao>/parteN.md` |

## Cenário (resultado de um teste)

| Campo | Regra |
|---|---|
| id | nome do teste pytest (`test_p2_senha_fraca_bloqueada[desktop]`) |
| parte | 1–8 |
| historia | US1–US8 e o número do cenário de aceitação que cobre (docstring `US2.4`) |
| veredito | `passou` \| `falhou` \| `instavel` \| `pulado` |
| duracao_s | número |
| detalhe | mensagem da falha (sem senha nem token) |
| problemas | erros de JS, console e 5xx capturados na página |
| captura | caminho do PNG (sempre em falha; nas visitas de tela, sempre) |

Transição: `executando → passou`; `executando → falhou → (nova tentativa) → passou = instavel`; `→ falhou = falhou`.

## Defeito (`defeitos.md`)

| Campo | Regra |
|---|---|
| id | `D-NNN` sequencial |
| parte / cenário | de onde veio |
| severidade | crítica (bloqueia uso ou vaza dado), alta (fluxo principal quebrado), média (contorno existe), baixa (visual/texto) |
| passos | numerados, reproduzíveis à mão (SC-005) |
| esperado / obtido | texto |
| evidência | captura de tela e/ou trecho do relatório |
| status | aberto \| corrigido (commit) \| não é defeito (motivo) |

## Usuário de teste

| Campo | Regra |
|---|---|
| email | `e2e-pN-<uuid8>@example.com` |
| perfil | `COLABORADOR` (ou `ADMIN` do seed) |
| senha | forte, gerada por execução, nunca gravada no relatório |
| setor | primeiro setor do seed (TI fica fora, para não virar atendente de chamados) |
