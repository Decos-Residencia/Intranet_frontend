"""Parte 5 — Área pessoal: agenda, Meu painel, tema, perfil e notificações (US5)."""
import re

import pytest

from apoio.api import unico
from apoio.telas import entrar_por_api, esperar_pronto, hash_atual, ir, painel

pytestmark = pytest.mark.parte5


def _criar_tarefa(pg, texto: str):
    pg.fill("#ag-texto", texto)
    pg.click("#ag-form button[type=submit]")
    item = pg.locator("#ag-lista li.agenda-item", has_text=texto)
    item.wait_for(state="visible")
    return item


def test_agenda_criar_editar_concluir_excluir(pagina, colaborador):
    """US5.2 — tarefa criada, editada, concluída e excluída; o servidor acompanha cada passo."""
    api = colaborador["api"]
    entrar_por_api(pagina, api.tokens, "#/agenda")
    texto = f"E2E agenda {unico()}"
    item = _criar_tarefa(pagina, texto)
    tid = item.get_attribute("data-id")

    item.locator(f'[data-ag-editar="{tid}"]').click()
    p = painel(pagina)
    editado = texto + " (editada)"
    p.locator("#ag-ed-texto").fill(editado)
    p.locator("button[type=submit]").click()
    pagina.locator("#ag-lista li.agenda-item", has_text=editado).wait_for(state="visible")

    pagina.locator(f'[data-ag-feito="{tid}"]').check()
    pagina.locator(f'#ag-lista li.agenda-feito[data-id="{tid}"]').wait_for()
    hoje = pagina.evaluate("location.hash").split("/")[-1]
    salvo = next(t for t in api.get(f"/agenda?data={hoje}") if str(t["id"]) == tid)
    assert salvo["feito"] and salvo["texto"] == editado, salvo

    pagina.locator(f'[data-ag-excluir="{tid}"]').click()
    try:
        pagina.locator('[data-action="confirm-yes"]').click(timeout=2000)
    except Exception:  # noqa: BLE001 - exclusão sem confirmação
        pass
    pagina.locator(f'#ag-lista li[data-id="{tid}"]').wait_for(state="detached")
    assert all(str(t["id"]) != tid for t in api.get(f"/agenda?data={hoje}")), "tarefa continua no servidor"


def test_painel_checkbox_da_agenda(pagina, colaborador):
    """US5.1 — marcar no Meu painel risca a tarefa, muda barra e pendências, e persiste; desmarcar volta."""
    api = colaborador["api"]
    texto = f"E2E painel {unico()}"
    entrar_por_api(pagina, api.tokens, "#/agenda")
    _criar_tarefa(pagina, texto)
    ir(pagina, "#/painel")
    pagina.wait_for_function("() => !/Carregando/.test(document.getElementById('painel-resumo')?.textContent || '')")
    item = pagina.locator(".painel-item", has_text=texto)
    caixa = item.locator("input[data-painel-agenda]")
    barra = pagina.locator(".painel-progresso")
    feitos_antes = int(barra.get_attribute("aria-valuenow"))
    pendencias = lambda: int((re.search(r"(\d+) pend", pagina.inner_text("#painel-resumo")) or [0, 0])[1])  # noqa: E731
    pend_antes = pendencias()

    caixa.check()
    pagina.locator(".painel-item.painel-feito", has_text=texto).wait_for()
    assert int(pagina.locator(".painel-progresso").get_attribute("aria-valuenow")) == feitos_antes + 1
    assert pendencias() == pend_antes - 1, pagina.inner_text("#painel-resumo")

    pagina.reload()
    esperar_pronto(pagina)
    assert pagina.locator(".painel-item", has_text=texto).locator("input[data-painel-agenda]").is_checked()

    pagina.locator(".painel-item", has_text=texto).locator("input[data-painel-agenda]").uncheck()
    pagina.wait_for_function("t => [...document.querySelectorAll('.painel-item')].some(li => li.textContent.includes(t) && !li.classList.contains('painel-feito'))", arg=texto)
    assert int(pagina.locator(".painel-progresso").get_attribute("aria-valuenow")) == feitos_antes


def test_tema_escuro_persiste(pagina, colaborador):
    """US5.3 — escolher o tema escuro aplica na hora e continua depois de recarregar."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/dashboard")
    pagina.click('[data-action="open-theme"]')
    pagina.click('[data-tema="dark"]')
    pagina.wait_for_function("() => document.documentElement.classList.contains('dark')")
    pagina.reload()
    esperar_pronto(pagina)
    assert pagina.evaluate("document.documentElement.classList.contains('dark')"), "tema escuro não persistiu"
    pagina.click('[data-action="open-theme"]')
    pagina.click('[data-tema="light"]')
    pagina.wait_for_function("() => !document.documentElement.classList.contains('dark')")


def test_perfil_mostra_dados_do_usuario(pagina, colaborador):
    """US5 — Meu perfil abre com nome, e-mail e setor de quem entrou."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/perfil")
    # Os dados ficam em campos somente leitura: junta o texto da tela com o valor dos campos.
    texto = pagina.inner_text("#app") + " " + " ".join(pagina.locator("#app input").evaluate_all("els => els.map(e => e.value)"))
    for dado in (colaborador["nome"], colaborador["email"], colaborador["setor"]["nome"]):
        assert dado in texto, f"{dado!r} não aparece no perfil"


def test_sino_mostra_e_marca_notificacao(pagina, colaborador):
    """US5.4 — inscrição confirmada gera aviso no sino; abrir e marcar como lida zera o contador."""
    api = colaborador["api"]
    evento = next(e for e in api.itens("/eventos") if e["inscricao"] == "INTRANET" and e["inscricoes_abertas"]
                  and not e["encerrado"] and not e["inscrito"] and not e["obrigatorio_id"])
    api.post(f"/eventos/{evento['id']}/inscricao")
    try:
        entrar_por_api(pagina, api.tokens, "#/dashboard")
        sino = pagina.locator('[data-action="open-notif"]').first
        pagina.wait_for_function("() => /não lidas/.test(document.querySelector('[data-action=open-notif]')?.getAttribute('aria-label') || '')",
                                 timeout=15000)
        sino.click()
        p = painel(pagina)
        assert p.locator(".notif-item.notif-unread").count() >= 1
        assert evento["titulo"][:20] in p.inner_text() or "inscri" in p.inner_text().lower()
        p.locator('[data-action="mark-read"]').click()
        pagina.wait_for_function("() => !/não lidas/.test(document.querySelector('[data-action=open-notif]')?.getAttribute('aria-label') || '')")
        ir(pagina, "#/notificacoes")
        assert hash_atual(pagina) == "#/notificacoes"
        # Só a tela: o painel fechado guarda a cópia antiga fora da área visível.
        assert pagina.locator("#app .notif-item").count() >= 1
        assert pagina.locator("#app .notif-item.notif-unread").count() == 0
    finally:
        api.delete(f"/eventos/{evento['id']}/inscricao")


def test_rotulo_do_sino_acompanha_o_contador(pagina, admin_api):
    """US5.4/D-014 — o nome acessível do sino acompanha o número quando ele muda sem redesenhar a tela."""
    from apoio.api import criar_colaborador
    api = criar_colaborador(admin_api, "p5")["api"]  # sem notificações ainda
    evento = next(e for e in api.itens("/eventos") if e["inscricao"] == "INTRANET" and e["inscricoes_abertas"]
                  and not e["encerrado"] and not e["inscrito"] and not e["obrigatorio_id"])
    entrar_por_api(pagina, api.tokens, f"#/eventos/{evento['id']}")
    rotulo = lambda: pagina.get_attribute('[data-action="open-notif"]', "aria-label")  # noqa: E731
    visivel = lambda: pagina.inner_text('[data-action="open-notif"]').strip()  # noqa: E731
    assert "não lidas" not in rotulo()
    try:
        pagina.locator('[data-action="inscrever-evento"]').click()
        pagina.wait_for_function("() => document.querySelector('[data-action=open-notif]').innerText.trim() !== ''", timeout=10000)
        assert visivel() in rotulo() and "não lidas" in rotulo(), f"sino mostra {visivel()!r} mas o rótulo diz {rotulo()!r}"
        pagina.click('[data-action="open-notif"]')
        painel(pagina).locator(".notif-item.notif-unread").first.click()
        pagina.wait_for_function("() => document.querySelector('[data-action=open-notif]').innerText.trim() === ''", timeout=10000)
        assert "não lidas" not in rotulo(), f"sem não lidas, mas o rótulo diz {rotulo()!r}"
    finally:
        api.delete(f"/eventos/{evento['id']}/inscricao")
