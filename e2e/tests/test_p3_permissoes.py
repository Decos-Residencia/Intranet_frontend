"""Parte 3 — Navegação e permissões por perfil (US3)."""
import pytest

from apoio.telas import (ROTAS_ADMIN, ROTAS_GESTAO, entrar, entrar_por_api, esperar_toast_sumir, hash_atual, ir,
                         texto_quebrado, toast)

pytestmark = pytest.mark.parte3


def test_admin_abre_todas_as_telas(pagina, admin_api):
    """US3.1 — o ADMIN abre todas as telas, sem ser devolvido e sem texto quebrado."""
    entrar_por_api(pagina, admin_api.tokens)
    falhas = []
    for rota in ROTAS_ADMIN:
        ir(pagina, rota)
        if not hash_atual(pagina).startswith(rota):
            falhas.append(f"{rota}: foi para {hash_atual(pagina)}")
        elif texto_quebrado(pagina):
            falhas.append(f"{rota}: texto quebrado {texto_quebrado(pagina)}")
    assert not falhas, "\n".join(falhas)


def test_colaborador_nao_abre_gestao(pagina, colaborador):
    """US3.2 — colaborador comum não vê links de gestão e cada rota de gestão volta ao Início com aviso."""
    entrar_por_api(pagina, colaborador["api"].tokens)
    links = pagina.locator('#app a[href^="#/admin/"]').evaluate_all("els => els.map(e => e.getAttribute('href'))")
    assert not links, f"links de gestão visíveis ao colaborador: {links}"
    falhas = []
    for rota in ROTAS_GESTAO:
        esperar_toast_sumir(pagina)
        pagina.evaluate("r => { location.hash = r }", rota)
        try:
            pagina.wait_for_function("() => location.hash === '#/dashboard'", timeout=5000)
        except Exception:  # noqa: BLE001
            falhas.append(f"{rota}: abriu para o colaborador")
            continue
        aviso = toast(pagina)
        if "restrito" not in aviso.lower():
            falhas.append(f"{rota}: aviso inesperado {aviso!r}")
    assert not falhas, "\n".join(falhas)


def test_funcionalidade_desligada_some_e_avisa(pagina, admin_api, colaborador):
    """US3.3 — módulo desligado para COLABORADOR some do menu e a rota avisa; religado, volta."""
    original = next(f for f in admin_api.get("/funcionalidades") if f["codigo"] == "vagas")["ligada_para"]
    try:
        admin_api.put("/funcionalidades/vagas", {"ligada_para": [p for p in original if p != "COLABORADOR"]})
        entrar(pagina, colaborador["email"], colaborador["senha"])
        assert pagina.locator('#app a[href="#/vagas"]').count() == 0, "Vagas continua no menu"
        pagina.evaluate("location.hash = '#/vagas'")
        pagina.wait_for_function("() => location.hash === '#/dashboard'", timeout=5000)
        assert "desativada" in toast(pagina)
    finally:
        admin_api.put("/funcionalidades/vagas", {"ligada_para": original})
    entrar_por_api(pagina, colaborador["api"].tokens, "#/vagas")
    assert hash_atual(pagina) == "#/vagas", "Vagas não voltou depois de religar"
    assert pagina.locator('#app a[href="#/vagas"]').count() >= 1
