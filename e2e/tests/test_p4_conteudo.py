"""Parte 4 — Conteúdo institucional (US4)."""
import pytest

from apoio.telas import entrar_por_api, hash_atual, ir, texto_quebrado

pytestmark = pytest.mark.parte4


def _confirmar_se_perguntar(pg):
    try:
        pg.locator('[data-action="confirm-yes"]').click(timeout=1500)
    except Exception:  # noqa: BLE001 - nem toda ação pede confirmação
        pass


def test_aviso_aberto_vira_lido(pagina, colaborador):
    """US4.1 — abrir o detalhe registra a leitura e o mural passa a mostrar "Lido"."""
    api = colaborador["api"]
    aviso = next(a for a in api.itens("/avisos") if not a["lido"])
    entrar_por_api(pagina, api.tokens, "#/avisos")
    cartao = pagina.locator(f'a[href="#/avisos/{aviso["id"]}"]').first
    assert "Não lido" in cartao.inner_text()
    cartao.click()
    pagina.wait_for_function(f"() => location.hash === '#/avisos/{aviso['id']}'")
    pagina.locator("#aviso-lido").wait_for(state="visible")
    assert next(a for a in api.itens("/avisos") if a["id"] == aviso["id"])["lido"], "leitura não foi gravada"
    ir(pagina, "#/avisos")
    assert "Lido" in pagina.locator(f'a[href="#/avisos/{aviso["id"]}"]').first.inner_text()


def test_inscrever_e_cancelar_evento(pagina, colaborador):
    """US4.2 — inscrever e cancelar em evento da intranet; o botão e o servidor acompanham."""
    api = colaborador["api"]
    evento = next(e for e in api.itens("/eventos") if e["inscricao"] == "INTRANET" and e["inscricoes_abertas"]
                  and not e["encerrado"] and not e["inscrito"] and not e["obrigatorio_id"])
    entrar_por_api(pagina, api.tokens, f"#/eventos/{evento['id']}")
    pagina.locator('[data-action="inscrever-evento"]').click()
    _confirmar_se_perguntar(pagina)
    pagina.locator('[data-action="cancelar-inscricao"]').wait_for(state="visible")
    assert next(e for e in api.itens("/eventos") if e["id"] == evento["id"])["inscrito"], "inscrição não gravada"
    pagina.locator('[data-action="cancelar-inscricao"]').click()
    _confirmar_se_perguntar(pagina)
    pagina.locator('[data-action="inscrever-evento"]').wait_for(state="visible")
    assert not next(e for e in api.itens("/eventos") if e["id"] == evento["id"])["inscrito"], "cancelamento não gravado"


def test_faq_busca_filtra(pagina, colaborador):
    """US4.3 — a busca do FAQ mostra só as perguntas relacionadas."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/faq")
    perguntas = pagina.locator("#faq-list .faq-q")
    total = perguntas.count()
    assert total >= 2
    pagina.fill("#faq-busca", "contracheque")
    pagina.wait_for_function("t => [...document.querySelectorAll('#faq-list .faq-q')].filter(e => e.offsetParent).length < t", arg=total)
    visiveis = [t for t in perguntas.all_inner_texts() if t.strip()]
    vis = pagina.locator("#faq-list .faq-q:visible")
    assert vis.count() >= 1, "busca não achou nada"
    assert all("contracheque" in t.lower() for t in vis.all_inner_texts()), visiveis
    pagina.fill("#faq-busca", "")
    pagina.wait_for_function("t => [...document.querySelectorAll('#faq-list .faq-q')].filter(e => e.offsetParent).length === t", arg=total)


def test_diretorio_por_setor_e_busca(pagina, colaborador):
    """US4.4 — diretório agrupado por setor; a busca por setor reduz os grupos."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/diretorio")
    grupos = pagina.locator("section.dir-setor")
    assert grupos.count() >= 2
    nomes = grupos.evaluate_all("els => els.map(e => e.getAttribute('aria-label'))")
    assert all(nomes) and len(set(nomes)) == len(nomes), f"grupos sem nome ou repetidos: {nomes}"
    assert colaborador["setor"]["nome"] in nomes
    pagina.fill("#dir-busca", colaborador["nome"])
    pagina.wait_for_function("() => document.querySelectorAll('section.dir-setor:not(.hidden)').length === 1", timeout=5000)
    visiveis = pagina.locator("section.dir-setor:visible")
    assert visiveis.count() == 1, f"busca pelo nome deixou {visiveis.count()} grupos"
    assert colaborador["nome"] in visiveis.first.inner_text()


@pytest.mark.parametrize("rota", ["#/aniversariantes", "#/aniversariantes/hoje", "#/documentos", "#/eventos"])
def test_telas_de_conteudo_abrem(pagina, colaborador, rota):
    """US4 — aniversariantes, documentos e eventos abrem sem texto quebrado."""
    entrar_por_api(pagina, colaborador["api"].tokens, rota)
    assert hash_atual(pagina) == rota
    assert not texto_quebrado(pagina), texto_quebrado(pagina)
