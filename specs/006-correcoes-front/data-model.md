# Data Model: Correções do frontend

Sem entidades novas de negócio. Estruturas usadas pela feature:

## Defeito (registro em `specs/005-e2e-playwright-suite/defeitos.md`)

Mesmos campos da 005 + **camada** (frontend/backend) e **navegador** quando específico. Status: `aberto` → `corrigido (commit)`; ao corrigir, o teste `xfail` vira teste normal.

## Referência visual (`e2e/visual/referencia/<navegador>/<perfil>_<rota>_<tamanho>_<tema>.png`)

Criada na primeira execução da parte 12 e aprovada pelo responsável; regiões variáveis (imagens, listas, datas, contadores) mascaradas.

## Sequência exploratória (`relatorios/<execução>/exploratorio_<perfil>.json`)

`{semente, acoes, achados:[{passo, motivo, hash, ultimas:[ações]}]}` — mesma semente e número de ações repetem a sequência.

## Mensagem de validação (D-011)

Ver [contracts/mensagens-validacao.md](contracts/mensagens-validacao.md).
