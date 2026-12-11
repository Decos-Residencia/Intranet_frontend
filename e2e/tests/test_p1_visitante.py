"""Parte 1 — Visitante e guarda de rotas (US1)."""
import pytest

from apoio.telas import (ROTAS_COLABORADOR, ROTAS_GESTAO, ROTAS_PUBLICAS, abrir_login, esperar_toast_sumir, hash_atual,
                         ir, nome_arquivo, rolagem_horizontal, texto_quebrado, toast)

pytestmark = pytest.mark.parte1

PRIVADAS = [r for r in ROTAS_COLABORADOR if r not in ROTAS_PUBLICAS and r != "#/trocar-senha"] + ROTAS_GESTAO


@pytest.mark.parametrize("tamanho", ["desktop", "celular"])
def test_rotas_publicas_abrem(abrir, capturar, tamanho):
    """US1.1 — telas públicas abrem sem erro, sem texto quebrado e sem dados de colaborador."""
    pg = abrir(tamanho)
    for rota in ROTAS_PUBLICAS:
        ir(pg, rota)
        assert hash_atual(pg) == rota, f"{rota} redirecionou para {hash_atual(pg)}"
        assert not texto_quebrado(pg), f"{rota}: texto quebrado {texto_quebrado(pg)}"
        assert pg.locator('[data-action="logout"]').count() == 0, f"{rota}: botão Sair para visitante"
        if tamanho == "celular":
            assert rolagem_horizontal(pg) <= 1, f"{rota}: rolagem horizontal de {rolagem_horizontal(pg)}px"
        capturar(pg, nome_arquivo(rota))


def test_rotas_privadas_voltam_ao_inicio(pagina):
    """US1.2 — cada tela de colaborador ou de gestão devolve o visitante ao Início com aviso."""
    ir(pagina, "#/dashboard")
    falhas = []
    for rota in PRIVADAS:
        esperar_toast_sumir(pagina)
        pagina.evaluate("r => { location.hash = r }", rota)
        try:
            pagina.wait_for_function("() => location.hash === '#/dashboard'", timeout=5000)
            aviso = toast(pagina)
        except Exception:  # noqa: BLE001
            falhas.append(f"{rota}: ficou em {hash_atual(pagina)}")
            continue
        if "colaboradores" not in aviso:
            falhas.append(f"{rota}: aviso inesperado {aviso!r}")
    assert not falhas, "\n".join(falhas)


def test_entrar_abre_formulario_e_login_direto_cai_no_inicio(pagina):
    """US1.3 — "Entrar" leva ao formulário; #/login aberto direto numa aba nova cai no Início."""
    pagina.goto(f"{pagina.base_front}#/login")
    pagina.wait_for_function("() => window.App && App.state && App.state.ready")
    assert hash_atual(pagina) == "#/dashboard"
    botao = pagina.locator('[data-action="entrar"]').first
    botao.click()
    pagina.wait_for_selector('[data-action="do-login"] input[name=email]')
    assert hash_atual(pagina) == "#/login"
    abrir_login(pagina)
    assert pagina.locator('[data-action="do-login"] input[name=email]').is_visible()
