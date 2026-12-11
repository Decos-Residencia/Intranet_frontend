"""Parte 11 — Teste exploratório: cliques e digitação aleatórios com semente fixa (spec 006, FR-009).

Repetir um achado: E2E_SEMENTE=<semente> E2E_ACOES=<n> pytest -m parte11 -k <perfil>.
"""
import json
import os
import random

import pytest

from apoio.telas import ROTAS_ADMIN, ROTAS_COLABORADOR, entrar_por_api, esperar_pronto

pytestmark = pytest.mark.parte11

ACOES = int(os.environ.get("E2E_ACOES", "2000"))
SEMENTE = int(os.environ.get("E2E_SEMENTE", "2026"))
TEXTOS = ["", "a", "Teste exploratório", "  ", "0", "-1", "99999999999", "<b>negrito</b>", "'; DROP TABLE x;--",
          "çãõ áéí ÀÜ", "😀👍", "x" * 300, "2026-02-30", "@@@", "\\n\\t", "null", "undefined"]

# Nada que apague, desative, saia, mude acesso ou dispare e-mail: o exploratório não pode estragar os dados de teste.
PROIBIDOS = ("logout", "deactivate", "delete", "excluir", "reactivate", "reenviar", "convite", "evento-status", "aviso-status",
             "export", "download", "print", "open-doc-url", "replace-doc", "save-", "importar", "celebrate")

CANDIDATOS = """(proibidos) => {
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'
                        && r.bottom > 0 && r.top < innerHeight * 3; };
  const raiz = document.getElementById('side-panel')?.classList.contains('open') ? '#side-panel' : 'body';
  const els = [...document.querySelectorAll(`${raiz} a[href], ${raiz} button, ${raiz} input, ${raiz} select, ${raiz} textarea, ${raiz} [role=button], ${raiz} summary`)]
    .filter(vis).filter(e => !e.disabled)
    .filter(e => !proibidos.some(p => (e.dataset.action || '').includes(p) || (e.id || '').includes(p)))
    .filter(e => !(e.type === 'submit' && location.hash.startsWith('#/admin')))      // não grava nada nas telas de gestão
    .filter(e => !(e.tagName === 'A' && /^(https?:|mailto:|tel:)/.test(e.getAttribute('href') || '')));
  els.forEach((e, i) => e.setAttribute('data-explora', i));
  return els.map(e => ({ i: [...els].indexOf(e), tag: e.tagName.toLowerCase(), tipo: e.type || '', acao: e.dataset.action || '',
                        texto: (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 30) }));
}"""


# Telas que mudam configuração global (módulos ligados, permissões dos perfis) na hora, sem botão "salvar":
# o exploratório não entra nelas e, por garantia, a configuração é restaurada no fim. As Configurações da própria
# conta (tamanho do texto, contraste...) continuam no exploratório, mas as preferências também voltam ao que eram.
FORA_DO_EXPLORATORIO = ("#/admin/funcionalidades", "#/admin/acessos")


@pytest.fixture
def configuracao_preservada(admin_api, colaborador):
    contas = (admin_api, colaborador["api"])
    preferencias = [{k: v for k, v in api.get("/auth/me")["preferencias"].items() if k != "atalhos"} for api in contas]
    funcionalidades = {f["codigo"]: f["ligada_para"] for f in admin_api.get("/funcionalidades")}
    perfis = {p["perfil"]: p["permissoes"] for p in admin_api.get("/acessos/perfis") if p["perfil"] != "ADMIN"}
    yield
    for codigo, ligada in funcionalidades.items():
        admin_api.put(f"/funcionalidades/{codigo}", {"ligada_para": ligada})
    for perfil, permissoes in perfis.items():
        admin_api.put(f"/acessos/perfis/{perfil}", {"permissoes": permissoes})
    for api, antes in zip(contas, preferencias):
        api.put("/auth/me/preferencias", antes)


@pytest.mark.parametrize("perfil", ["colaborador", "admin"])
def test_exploratorio_sem_erro(abrir, admin_api, colaborador, request, configuracao_preservada, perfil):
    """FR-009/SC-007 — N ações aleatórias sem erro de script, tela em branco ou "Carregando…" preso."""
    rnd = random.Random(f"{SEMENTE}-{perfil}")
    pg = abrir(rnd.choice(["desktop", "celular"]))
    tokens = (admin_api if perfil == "admin" else colaborador["api"]).tokens
    rotas = [r for r in (ROTAS_ADMIN if perfil == "admin" else ROTAS_COLABORADOR) if r not in FORA_DO_EXPLORATORIO]
    entrar_por_api(pg, tokens)
    historico, achados = [], []

    def registrar(motivo):
        achados.append({"passo": len(historico), "motivo": motivo, "hash": pg.evaluate("location.hash"), "ultimas": historico[-8:]})

    for passo in range(ACOES):
        antes = len(pg.problemas)
        try:
            if passo % 40 == 0 or rnd.random() < 0.03:
                rota = rnd.choice(rotas)
                historico.append(f"ir {rota}")
                pg.evaluate("r => { location.hash = r }", rota)
            else:
                alvos = pg.evaluate(CANDIDATOS, list(PROIBIDOS))
                if not alvos:
                    pg.keyboard.press("Escape")
                    historico.append("Esc (sem alvos)")
                    continue
                alvo = rnd.choice(alvos)
                el = pg.locator(f'[data-explora="{alvo["i"]}"]').first
                if alvo["tag"] in ("input", "textarea") and alvo["tipo"] not in ("checkbox", "radio", "submit", "button", "file", "range", "color"):
                    texto = rnd.choice(TEXTOS)
                    historico.append(f"digitar {texto[:20]!r} em {alvo['tag']}[{alvo['tipo']}] {alvo['texto']!r}")
                    el.fill(texto, timeout=2000)
                    if rnd.random() < 0.3:
                        el.press("Enter", timeout=2000)
                elif alvo["tag"] == "select":
                    historico.append(f"escolher opção em select {alvo['texto']!r}")
                    n = el.locator("option").count()
                    if n:
                        el.select_option(index=rnd.randrange(n), timeout=2000)
                elif alvo["tipo"] == "file":
                    continue
                else:
                    historico.append(f"clicar {alvo['tag']} {alvo['acao'] or ''} {alvo['texto']!r}")
                    el.click(timeout=2000, no_wait_after=True)
            pg.wait_for_timeout(rnd.choice([0, 50, 150]))
            if rnd.random() < 0.02:
                pg.keyboard.press("Escape")
        except Exception as e:  # noqa: BLE001 - elemento sumiu entre a escolha e o clique: comum e não é defeito
            if "Target page, context or browser has been closed" in str(e):
                registrar("navegador fechou")
                break
        if pg.evaluate("location.hash") in FORA_DO_EXPLORATORIO:
            historico.append("voltar (tela de configuração global)")
            pg.evaluate("r => { location.hash = r }", rotas[0])
        if len(pg.problemas) > antes:
            for prob in pg.problemas[antes:]:
                registrar(prob)
        if passo % 50 == 49:
            try:
                esperar_pronto(pg)
            except Exception:  # noqa: BLE001
                registrar("a tela não terminou de carregar em 20 s")
            vazio = pg.evaluate("() => (document.getElementById('app')?.innerText || '').trim().length < 20")
            if vazio:
                registrar("tela em branco")
    destino = request.config._e2e["pasta"] / f"exploratorio_{perfil}.json"
    destino.write_text(json.dumps({"semente": SEMENTE, "acoes": ACOES, "achados": achados}, ensure_ascii=False, indent=1))
    pg.problemas.clear()  # já viraram achados, com a sequência que os reproduz
    assert not achados, f"{len(achados)} achado(s) — semente {SEMENTE} ({destino.name}):\n" + \
        "\n".join(f"passo {a['passo']} em {a['hash']}: {a['motivo'][:200]}\n   últimas ações: {a['ultimas'][-4:]}" for a in achados[:10])
