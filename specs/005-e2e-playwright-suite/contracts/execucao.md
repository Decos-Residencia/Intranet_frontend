# Contrato de execução da suíte E2E

## Comandos

| Comando (em `e2e/`) | Efeito |
|---|---|
| `./ambiente.sh up` | Sobe Postgres (5433), aplica migrations, seed + seed_demo, API (8000) e front (5500). Idempotente. |
| `./ambiente.sh status` | Mostra o que está no ar |
| `./ambiente.sh down` | Derruba os três; `down --apagar` também apaga o banco |
| `pytest` | Roda as 8 partes |
| `pytest -m parte2` | Roda só uma parte |
| `pytest -m "parte5 or parte6"` | Roda partes escolhidas |
| `pytest -k celular` | Só os cenários em tamanho de celular |

## Variáveis

| Variável | Padrão | Uso |
|---|---|---|
| `INTRANET_BACKEND` | `../../Intranet_backend` | pasta do backend (lê o `.env` e roda os comandos) |
| `E2E_FRONT_URL` | `http://localhost:5500/index.html` | front; precisa ser localhost |
| `E2E_API_URL` | `http://localhost:8000` | API; precisa ser localhost |
| `E2E_HEADED` | vazio | `1` abre o navegador visível |
| `E2E_SLOWMO` | `0` | milissegundos entre ações, para depurar |

## Saídas

```text
e2e/relatorios/AAAA-MM-DD_HHMMSS/
├── resumo.md          # tabela parte × passou/falhou/instável/pulado
├── parte1.md … parte8.md
├── resultado.json     # lista de Cenário (data-model.md)
└── capturas/<teste>.png
```

Código de saída: 0 se nenhum cenário `falhou`; 1 caso contrário (instável não reprova, mas aparece em destaque no resumo).
