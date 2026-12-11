"""Parte 10 — Rede ruim e falhas do servidor no meio do uso (spec 006, FR-008)."""
import re
import time

import pytest

from apoio.api import unico
from apoio.telas import abrir_login, entrar_por_api, esperar_pronto, ir, painel, toast

pytestmark = pytest.mark.parte10

API_RE = re.compile(r"https?://(localhost|127\.0\.0\.1):8000/")


def _sem_carregando_preso(pg, segundos: int = 25) -> None:
    pg.wait_for_function("() => !/Carregando…|Carregando\\.\\.\\./.test(document.getElementById('app').innerText)",
                         timeout=segundos * 1000)


@pytest.fixture
def tolerar_erros_de_rede(abrir):
    """Nestes testes a falha é provocada: erros de rede no console são esperados; erro de JS continua reprovando."""
    def _limpar(pg):
        pg.problemas[:] = [p for p in pg.problemas if p.startswith("erro de JS")]
    return _limpar


def test_estilos_externos_fora_do_ar(abrir):
    """FR-008 — se a CDN de estilos estiver bloqueada (firewall do hospital, rede instável), a tela continua usável."""
    pg = abrir("celular")
    pg.route("https://cdn.tailwindcss.com/**", lambda r: r.abort())
    pg.goto(f"{pg.base_front}#/dashboard")
    esperar_pronto(pg)
    pg.problemas[:] = [p for p in pg.problemas if "tailwind" not in p.lower() and "Failed to load" not in p]
    maior_icone = pg.evaluate("Math.max(...[...document.querySelectorAll('#app svg')].map(s => s.getBoundingClientRect().width))")
    assert maior_icone <= 64, f"sem a CDN os ícones ficam com {maior_icone:.0f}px de largura (tela sem estilo)"


def test_api_fora_do_ar_e_volta(abrir):
    """FR-008 — API fora do ar ao abrir: tela de conexão com "Tentar novamente", que funciona quando a API volta."""
    pg = abrir("desktop")
    pg.route(API_RE, lambda r: r.abort("connectionrefused"))
    pg.goto(f"{pg.base_front}#/dashboard")
    pg.wait_for_function("() => window.App && App.state && (App.state.ready || App.state.loadError)", timeout=30000)
    pg.get_by_role("button", name="Tentar novamente").wait_for()
    pg.unroute(API_RE)
    pg.problemas.clear()
    pg.get_by_role("button", name="Tentar novamente").click()
    esperar_pronto(pg)
    assert "Não foi possível conectar" not in pg.inner_text("body")


@pytest.mark.parametrize("falha", ["500", "offline", "demora"])
def test_salvar_tarefa_com_falha(abrir, colaborador, tolerar_erros_de_rede, falha):
    """FR-008 — salvar tarefa com servidor em erro, sem rede ou demorando: mensagem clara, nada travado, texto preservado."""
    pg = abrir("desktop")
    entrar_por_api(pg, colaborador["api"].tokens, "#/agenda")
    texto = f"E2E rede {falha} {unico()}"
    pendentes = []
    if falha == "500":
        pg.route("**/agenda", lambda r: r.fulfill(status=500, content_type="application/json",
                                                  body='{"detail":"Erro interno do servidor."}')
                 if r.request.method == "POST" else r.continue_())
    elif falha == "demora":
        pg.route("**/agenda", lambda r: pendentes.append(r) if r.request.method == "POST" else r.continue_())
    pg.fill("#ag-texto", texto)
    if falha == "offline":
        pg.context.set_offline(True)
    inicio = time.time()
    pg.click("#ag-form button[type=submit]")
    pg.wait_for_function("() => { const e = document.getElementById('ag-erro'); const t = document.getElementById('toast');"
                         " return (e && !e.classList.contains('hidden') && e.textContent.trim()) ||"
                         " (t && t.offsetParent && t.textContent.trim()); }", timeout=25000)
    demorou = time.time() - inicio
    mensagem = (pg.text_content("#ag-erro") or "").strip() or (pg.text_content("#toast") or "").strip()
    pg.context.set_offline(False)
    tolerar_erros_de_rede(pg)
    assert mensagem and not re.search(r"\b(TypeError|undefined|Failed to fetch|NetworkError|AbortError)\b", mensagem), \
        f"mensagem técnica ou vazia: {mensagem!r}"
    assert demorou <= 25, f"levou {demorou:.0f}s para avisar"
    assert pg.input_value("#ag-texto") == texto, "o texto digitado se perdeu"
    assert pg.locator("#ag-form button[type=submit]").is_enabled(), "botão ficou desabilitado"
    for r in pendentes:
        r.abort()


def test_enviar_chamado_com_servidor_em_erro(abrir, colaborador, tolerar_erros_de_rede):
    """FR-008 — enviar chamado com o servidor em erro: aviso claro e o formulário continua preenchido para tentar de novo."""
    pg = abrir("desktop")
    entrar_por_api(pg, colaborador["api"].tokens, "#/painel")
    pg.route("**/chamados", lambda r: r.fulfill(status=503, content_type="application/json", body='{"detail":"Serviço indisponível."}')
             if r.request.method == "POST" else r.continue_())
    pg.evaluate("App.openChamadoPanel('ti')")
    p = painel(pg)
    p.locator("input[name=titulo]").fill("E2E chamado com erro")
    p.locator("input[name=local]").fill("Sala 1")
    p.locator("textarea[name=descricao]").fill("Servidor em erro durante o envio (E2E).")
    p.locator("button[type=submit]").click()
    aviso = toast(pg)
    tolerar_erros_de_rede(pg)
    assert aviso and "undefined" not in aviso
    assert pg.evaluate("document.getElementById('side-panel').classList.contains('open')"), "o painel fechou e o texto se perdeu"
    assert p.locator("input[name=titulo]").input_value() == "E2E chamado com erro"
    assert p.locator("button[type=submit]").is_enabled()


def test_login_com_servidor_em_erro(abrir, colaborador, tolerar_erros_de_rede):
    """FR-008 — entrar com o servidor em erro: aviso claro e o botão "Acessar" volta a funcionar."""
    pg = abrir("desktop")
    abrir_login(pg)
    pg.route("**/auth/login", lambda r: r.fulfill(status=500, content_type="application/json", body='{"detail":"Erro interno do servidor."}'))
    pg.fill('[data-action="do-login"] input[name=email]', colaborador["email"])
    pg.fill('[data-action="do-login"] input[name=senha]', colaborador["senha"])
    pg.click('[data-action="do-login"] button[type=submit]')
    aviso = toast(pg)
    tolerar_erros_de_rede(pg)
    botao = pg.locator('[data-action="do-login"] button[type=submit]')
    assert aviso and "undefined" not in aviso
    assert botao.is_enabled() and botao.inner_text().strip() == "Acessar"


@pytest.mark.parametrize("rota,recurso", [("#/avisos", "**/avisos*"), ("#/eventos", "**/eventos*"), ("#/faq", "**/faqs*"),
                                          ("#/diretorio", "**/usuarios*"), ("#/painel", "**/painel/**"),
                                          ("#/notificacoes", "**/notificacoes*")])
def test_tela_com_lista_em_erro(abrir, colaborador, tolerar_erros_de_rede, rota, recurso):
    """FR-008 — se a lista da tela falhar no servidor, a pessoa vê aviso e nada fica em "Carregando…"."""
    pg = abrir("desktop")
    entrar_por_api(pg, colaborador["api"].tokens, "#/dashboard")
    pg.route(recurso, lambda r: r.fulfill(status=500, content_type="application/json", body='{"detail":"Erro interno do servidor."}')
             if r.request.method == "GET" else r.continue_())
    ir(pg, rota)
    _sem_carregando_preso(pg)
    tolerar_erros_de_rede(pg)
    texto = pg.inner_text("#app")
    assert not re.search(r"\bundefined\b|\[object Object\]", texto)


@pytest.mark.skipif("config.getoption('--navegador') != 'chromium'", reason="emulação de rede 3G só no Chromium (CDP)")
@pytest.mark.xfail(strict=False, reason="D-007 (restante): 157 arquivos separados; só cai com empacotamento dos scripts (build)")
def test_rede_lenta_3g(abrir, colaborador):
    """FR-008/SC-006 — em 3G lento, o Início e o Meu painel abrem por completo em até 25 s."""
    pg = abrir("celular")
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 400,
                                                  "downloadThroughput": 400 * 1024 / 8, "uploadThroughput": 400 * 1024 / 8})
    pg.set_default_timeout(30000)  # cada etapa pode demorar em 3G; o limite que importa é o total abaixo
    inicio = time.time()
    entrar_por_api(pg, colaborador["api"].tokens, "#/painel")
    _sem_carregando_preso(pg)
    assert time.time() - inicio <= 25, f"levou {time.time() - inicio:.0f}s"
