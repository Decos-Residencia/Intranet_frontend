# Suíte E2E da Intranet (Playwright)

Testes de ponta a ponta do frontend contra o backend real local, divididos em 8 partes que rodam sozinhas.
Especificação, plano e registro de defeitos: [`specs/005-e2e-playwright-suite/`](../specs/005-e2e-playwright-suite/).

| Parte | Marcador | O que cobre |
|---|---|---|
| 1 | `parte1` | Visitante: telas públicas e bloqueio das privadas |
| 2 | `parte2` | Login, sair, refresh token, senha temporária, regras de senha forte, recuperação |
| 3 | `parte3` | Permissões por perfil e funcionalidades desligadas |
| 4 | `parte4` | Avisos (leitura), eventos (inscrição), FAQ, diretório, aniversariantes |
| 5 | `parte5` | Agenda, Meu painel (checkbox), tema, perfil, notificações |
| 6 | `parte6` | Chamados de TI e evento adverso, Meus chamados, fila do ADMIN |
| 7 | `parte7` | Administração: usuários, setores, avisos, eventos, FAQ, auditoria |
| 8 | `parte8` | Todas as telas × perfis × desktop/celular, foco/Esc, rótulos, contraste no escuro, paginação no celular |
| 9 | `parte9` | Acessibilidade completa (axe-core, WCAG 2.2 AA) em todas as telas, 3 perfis × 2 temas |
| 10 | `parte10` | Rede ruim e falhas: servidor com erro/demora, sem conexão, CDN bloqueada, 3G lento |
| 11 | `parte11` | Exploratório: cliques e digitação aleatórios com semente (`E2E_ACOES`, `E2E_SEMENTE`) |
| 12 | `parte12` | Visual: texto cortado, referência aprovada, CSS estático = antiga CDN, "pausar" livre no celular |

## Preparar (uma vez)

Pré-requisitos: PostgreSQL 16 (`/usr/lib/postgresql/16/bin`), Python 3.12 e o `Intranet_backend` ao lado deste repositório,
com `.venv` e `.env` de desenvolvimento (precisa de `SEED_ADMIN_EMAIL` e `SEED_ADMIN_PASSWORD`).

```bash
cd Intranet_frontend/e2e
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium firefox webkit
```

## Rodar

```bash
./ambiente.sh up              # Postgres (5433) + migrations + seed, API (8000) e front (5500)
.venv/bin/pytest -m parte2    # uma parte
.venv/bin/pytest -m "parte5 or parte6"
.venv/bin/pytest              # tudo
./ambiente.sh down            # derruba; "down --apagar" também apaga o banco de teste
```

Outros navegadores: `--navegador=firefox` ou `--navegador=webkit` (Safari; o "celular" vira um iPhone 13). No WSL sem
sudo, rode `./webkit-deps.sh` uma vez antes do WebKit. O exploratório (parte 11) é longo: ~25 min por 1 000 ações; para
repetir um achado use a mesma `E2E_SEMENTE` e `E2E_ACOES`.

Desempenho: `./lighthouse.sh` (precisa de Node) grava notas por tela em `relatorios/lighthouse/<data-hora>/resumo.txt`.

Teste visual: a referência fica em `visual/referencia/<navegador>/`. Na primeira execução ela é criada (teste pulado).
Para aprovar uma mudança visual intencional, confira a captura e apague o PNG correspondente antes de rodar de novo.

Opções úteis: `E2E_HEADED=1` abre o navegador; `E2E_SLOWMO=300` desacelera as ações; `--sem-nova-tentativa` não refaz o
teste que falhou. `INTRANET_BACKEND` aponta para outro caminho do backend. A suíte só aceita `localhost`/`127.0.0.1`.

## Relatório

Cada execução grava `relatorios/<data-hora>/`:

- `resumo.md` — tabela por parte: ✅ passou, ❌ falhou, ⚠️ instável (falhou e passou na nova tentativa), 🐞 defeito
  conhecido (teste `xfail` ligado a um registro em `defeitos.md`), ⏭️ pulado.
- `parte1.md` … `parte8.md` — cada cenário, a história que cobre, o erro e as capturas.
- `resultado.json` e `capturas/`.

O teste falha também se aparecer, durante ele, erro de JavaScript, `console.error` ou resposta 5xx da API.

## Quando algo falhar

1. Abra a captura em `capturas/` e rode a parte de novo com `E2E_HEADED=1`.
2. Se for do teste (seletor, espera), corrija o teste.
3. Se for do produto e se repetir, registre em `specs/005-e2e-playwright-suite/defeitos.md` (passos, esperado, obtido,
   severidade, evidência) e marque o cenário com `@pytest.mark.xfail(strict=True, reason="D-NNN: ...")`. Quando o defeito
   for corrigido, o `xfail` estrito passa a falhar e avisa para tirar a marcação.

## Como os dados de teste são criados

Cada arquivo de parte cria o próprio colaborador pela API (`e2e-pN-<id>@example.com`) e dá nomes únicos ao que cria
(`E2E ... <id>`), então as partes rodam em qualquer ordem e mais de uma vez no mesmo banco. Nada é apagado no fim:
o banco é descartável (`./ambiente.sh down --apagar`).
