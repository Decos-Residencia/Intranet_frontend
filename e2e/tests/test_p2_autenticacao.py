"""Parte 2 — Autenticação e senha forte (US2)."""
import json

import pytest

from apoio.api import Api, criar_colaborador, senha_forte
from apoio.senha import CASOS, veredito_backend
from apoio.telas import SESSION_KEY, entrar, linha_usuario, esperar_pronto, esperar_toast_sumir, hash_atual, ir, painel, sair, toast

pytestmark = pytest.mark.parte2

REGRAS_FORCA = ["len", "mai", "min", "num", "esp"]


def test_login_senha_errada_logout(pagina, colaborador):
    """US2.1, US2.6 — senha errada é recusada; login certo entra; sair volta a visitante."""
    entrar(pagina, colaborador["email"], "Errada#2026x", esperar_sair_do_login=False)
    aviso = toast(pagina)
    assert hash_atual(pagina) == "#/login" and aviso, f"senha errada: hash={hash_atual(pagina)} aviso={aviso!r}"
    esperar_toast_sumir(pagina)
    entrar(pagina, colaborador["email"], colaborador["senha"])
    assert hash_atual(pagina) == "#/dashboard"
    assert pagina.locator('[data-action="logout"]').count() == 1
    sair(pagina)
    ir(pagina, "#/perfil")
    assert hash_atual(pagina) == "#/dashboard", "depois de sair, #/perfil ainda abre"
    assert pagina.evaluate("k => localStorage.getItem(k)", SESSION_KEY) in (None, "null")


def test_refresh_token_renova_sessao(pagina, colaborador):
    """US2.2 — access token inválido é renovado sozinho; refresh inválido volta a visitante com aviso."""
    entrar(pagina, colaborador["email"], colaborador["senha"])
    antes = json.loads(pagina.evaluate("k => localStorage.getItem(k)", SESSION_KEY))
    pagina.evaluate("""k => { const s = JSON.parse(localStorage.getItem(k)); s.accessToken = 'x.y.z'; s.accessExpiresAt = 0;
                        localStorage.setItem(k, JSON.stringify(s)); }""", SESSION_KEY)
    pagina.reload()
    esperar_pronto(pagina)
    ir(pagina, "#/perfil")
    assert hash_atual(pagina) == "#/perfil", "sessão não se renovou"
    depois = json.loads(pagina.evaluate("k => localStorage.getItem(k)", SESSION_KEY))
    assert depois["refreshToken"] != antes["refreshToken"], "refresh token não foi rotacionado"
    # Refresh já rotacionado (outra aba usou antes): a sessão cai e a pessoa continua como visitante.
    _forcar_refresh(pagina, antes["refreshToken"])
    assert not pagina.evaluate("App.state.auth"), "sessão continuou com refresh revogado"
    assert "sessão expirou" in toast(pagina)
    pagina.wait_for_timeout(1200)  # D-016: o aviso não pode ser trocado logo em seguida pelo de "área para colaboradores"
    assert "sessão expirou" in (pagina.text_content("#toast") or ""), pagina.text_content("#toast")
    ir(pagina, "#/perfil")
    assert hash_atual(pagina) == "#/dashboard"


def _forcar_refresh(pg, refresh: str) -> None:
    pg.evaluate("""([k, rt]) => { const s = JSON.parse(localStorage.getItem(k)); s.accessToken = 'x.y.z';
                    s.refreshToken = rt; s.accessExpiresAt = 0; localStorage.setItem(k, JSON.stringify(s)); }""",
                [SESSION_KEY, refresh])
    pg.reload()
    pg.wait_for_function("() => window.App && App.state && (App.state.ready || App.state.loadError)", timeout=15000)


def test_refresh_mal_formado_volta_a_visitante(pagina, colaborador):
    """US2.2 (borda) — refresh corrompido no navegador deve derrubar a sessão como um refresh revogado."""
    entrar(pagina, colaborador["email"], colaborador["senha"])
    _forcar_refresh(pagina, "invalido")
    assert not pagina.evaluate("App.state.loadError"), pagina.inner_text("#app")[:200]
    assert not pagina.evaluate("App.state.auth"), "a sessão corrompida continuou ativa"
    assert "sessão expirou" in toast(pagina).lower()
    pagina.problemas[:] = [p for p in pagina.problemas if "422" not in p]


def test_senha_temporaria_obriga_troca(pagina, admin_api, cfg):
    """US2.3 — com senha temporária só #/trocar-senha abre; outras rotas voltam para lá."""
    usuario = criar_colaborador(admin_api, "p2")
    temporaria = senha_forte()
    admin_api.put(f"/usuarios/{usuario['id']}", {"senha": temporaria})
    entrar(pagina, usuario["email"], temporaria)
    assert hash_atual(pagina) == "#/trocar-senha"
    for rota in ("#/dashboard", "#/perfil", "#/agenda", "#/admin/usuarios"):
        pagina.evaluate("r => { location.hash = r }", rota)
        pagina.wait_for_function("() => location.hash === '#/trocar-senha'", timeout=5000)
    assert pagina.locator('[data-action="logout"]').count() == 1, "sem botão Sair na troca obrigatória"
    nova = senha_forte()
    pagina.fill("#ts-atual", temporaria)
    pagina.fill("#ts-nova", nova)
    pagina.fill("#ts-conf", nova)
    pagina.click("#form-trocar-senha button[type=submit]")
    pagina.wait_for_function("() => location.hash === '#/dashboard'", timeout=10000)
    assert Api.entrar(cfg["api"], usuario["email"], nova).token


def _regras_verdes(pg, raiz: str) -> set[str]:
    return set(pg.locator(f"{raiz} [data-regra].text-green-700").evaluate_all("els => els.map(e => e.dataset.regra)"))


def test_regras_de_senha_batem_com_o_servidor(pagina, cfg):
    """US2.4, FR-007 — o veredito do front é o mesmo do validate_password do backend em todos os casos."""
    servidor = veredito_backend(cfg["backend"])
    ir(pagina, "#/dashboard")
    front = pagina.evaluate("cs => Object.fromEntries(cs.map(s => [s, !UI.faltaNaSenha(s)]))", CASOS)
    divergentes = {s: (front[s], servidor[s]) for s in CASOS if front[s] != servidor[s]}
    assert not divergentes, f"front x servidor divergem: {divergentes}"


def test_regras_no_painel_do_admin(pagina, admin_api, cfg):
    """US2.4 — painel Redefinir senha: regras ficam verdes, fraca é barrada, forte é aceita."""
    alvo = criar_colaborador(admin_api, "p2")
    entrar(pagina, *cfg["admin"])
    linha_usuario(pagina, alvo["email"]).locator('[data-action="open-senha"]').click()
    p = painel(pagina)
    assert p.locator("[data-regra]").count() == 6
    p.locator("input[name=senha]").fill("abcdefg1")
    p.locator("input[name=confirmacao]").fill("abcdefg1")
    assert _regras_verdes(pagina, "#side-panel") == {"len", "min", "num", "eq"}
    enviados = []
    pagina.on("request", lambda r: "/usuarios/" in r.url and r.method == "PUT" and enviados.append(r.url))
    p.locator("button[type=submit]").click()
    aviso = toast(pagina)
    assert "maiúscula" in aviso, aviso
    assert not enviados, "a senha fraca foi enviada ao servidor"
    esperar_toast_sumir(pagina)
    forte = senha_forte()
    p.locator("input[name=senha]").fill(forte)
    p.locator("input[name=confirmacao]").fill(forte)
    assert _regras_verdes(pagina, "#side-panel") == set(REGRAS_FORCA) | {"eq"}
    with pagina.expect_response(lambda r: f"/usuarios/{alvo['id']}" in r.url and r.request.method == "PUT") as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status == 200
    assert "temporária" in toast(pagina)


def test_regras_na_troca_de_senha(pagina, colaborador):
    """US2.4 — Trocar senha: mostra as regras novas e barra senha sem maiúscula e igual à atual."""
    entrar(pagina, colaborador["email"], colaborador["senha"])
    ir(pagina, "#/trocar-senha")
    regras = pagina.locator("#ts-regras [data-regra]").evaluate_all("els => els.map(e => e.dataset.regra)")
    assert set(REGRAS_FORCA) <= set(regras), regras
    pagina.fill("#ts-atual", colaborador["senha"])
    for fraca, falta in (("semmaiuscula1!", "maiúscula"), ("SEMMINUSCULA1!", "minúscula"), ("SemNumero!!", "número"),
                         ("SemEspecial12", "especial"), ("Ab1!", "8 caracteres")):
        pagina.fill("#ts-nova", fraca)
        pagina.fill("#ts-conf", fraca)
        pagina.click("#form-trocar-senha button[type=submit]")
        aviso = toast(pagina)
        assert falta in aviso and hash_atual(pagina) == "#/trocar-senha", f"{fraca}: {aviso!r}"
        esperar_toast_sumir(pagina)
    pagina.fill("#ts-nova", colaborador["senha"])
    pagina.fill("#ts-conf", colaborador["senha"])
    pagina.click("#form-trocar-senha button[type=submit]")
    assert "diferente" in toast(pagina)


def test_recuperacao_de_senha(pagina, colaborador):
    """US2.5 — pedido neutro; link inválido avisa; nova senha barra fraca; sucesso (simulado) vai ao login."""
    ir(pagina, "#/dashboard")
    ir(pagina, "#/login")
    pagina.locator("summary", has_text="Esqueci minha senha").click()
    pagina.fill("#form-esqueceu-senha input[name=email]", colaborador["email"])
    with pagina.expect_response(lambda r: "/auth/forgot-password" in r.url) as rr:
        pagina.click("#form-esqueceu-senha button[type=submit]")
    aviso = toast(pagina)
    assert rr.value.status < 500, f"forgot-password respondeu {rr.value.status}"
    assert aviso, "nenhuma resposta ao pedir recuperação"
    esperar_toast_sumir(pagina)

    pagina.goto(f"{pagina.base_front}#/redefinir-senha")
    esperar_pronto(pagina)
    assert pagina.locator("#rs-sem-token").is_visible(), "link sem token não avisa"

    # Como o link do e-mail: abre numa aba nova (a prova fica só em memória).
    pagina.route("**/auth/reset-password", lambda rota: rota.fulfill(status=200, content_type="application/json", body="{}"))
    pagina.goto("about:blank")
    pagina.goto(f"{pagina.base_front}#/redefinir-senha?type=recovery&token_hash=e2e-token-falso")
    esperar_pronto(pagina)
    assert "token_hash" not in pagina.url, "o token ficou na barra de endereço"
    regras = pagina.locator("#rs-regras [data-regra]").evaluate_all("els => els.map(e => e.dataset.regra)")
    assert set(REGRAS_FORCA) <= set(regras), regras
    pagina.fill("#rs-nova", "fraca12!")
    pagina.fill("#rs-conf", "fraca12!")
    pagina.click("#form-redefinir-senha button[type=submit]")
    assert "maiúscula" in toast(pagina)
    esperar_toast_sumir(pagina)
    forte = senha_forte()
    pagina.fill("#rs-nova", forte)
    pagina.fill("#rs-conf", forte)
    pagina.click("#form-redefinir-senha button[type=submit]")
    pagina.wait_for_function("() => location.hash === '#/login'", timeout=8000)
    assert "sucesso" in toast(pagina)
