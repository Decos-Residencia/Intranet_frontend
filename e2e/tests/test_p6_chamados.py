"""Parte 6 — Chamados: TI, evento adverso, Meus chamados e fila do ADMIN (US6)."""
import pytest

from apoio.api import unico
from apoio.telas import entrar_por_api, ir, painel, toast

pytestmark = pytest.mark.parte6


def _abrir_chamado_ti(pg, titulo: str) -> None:
    pg.evaluate("App.openChamadoPanel('ti')")
    p = painel(pg)
    p.locator("input[name=titulo]").fill(titulo)
    p.locator("select[name=categoria]").select_option(index=0)
    p.locator("input[name=local]").fill("Recepção Central, sala 2")
    p.locator("textarea[name=descricao]").fill("Teste automatizado E2E do fluxo de chamado de TI.")
    with pg.expect_response(lambda r: r.url.rstrip("/").endswith("/chamados") and r.request.method == "POST") as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status in (200, 201), f"POST /chamados respondeu {rr.value.status}"


def _meu_chamado(api, titulo: str) -> dict | None:
    return next((c for c in api.itens("/chamados/meus") if c.get("titulo") == titulo), None)


def test_chamado_ti_vai_para_meus_chamados_e_fila(abrir, colaborador, admin_api):
    """US6.1, US6.2 — chamado de TI aparece em Meus chamados e na fila; ADMIN assume e muda o status; o colaborador vê."""
    titulo = f"E2E TI {unico()}"
    col = abrir("desktop")
    entrar_por_api(col, colaborador["api"].tokens, "#/painel")
    _abrir_chamado_ti(col, titulo)
    chamado = _meu_chamado(colaborador["api"], titulo)
    assert chamado and chamado["status"] == "ABERTO", chamado
    ir(col, "#/painel")
    col.locator("#painel-ch-lista li", has_text=chamado["protocolo"]).wait_for()

    adm = abrir("desktop")
    entrar_por_api(adm, admin_api.tokens, "#/admin/chamados")
    adm.fill("#ch-busca", chamado["protocolo"])
    linha = adm.locator(f'#ch-rows tr[data-id="{chamado["id"]}"]')
    linha.wait_for()
    linha.locator('[data-action="chamado-abrir"]').click()
    p = painel(adm)
    # "Assumir chamado" tem teste próprio (D-002); o ADMIN atende sem assumir.
    form = p.locator('form[data-form="chamado-admin"]')
    form.locator("select[name=status]").select_option("EM_ANALISE")
    form.locator("textarea[name=resposta_admin]").fill("Em análise pela equipe (E2E).")
    with adm.expect_response(lambda r: f"/chamados/{chamado['id']}" in r.url and r.request.method in ("PUT", "PATCH")) as rr:
        form.locator("button[type=submit]").click()
    assert rr.value.status == 200, rr.value.status

    assert _meu_chamado(colaborador["api"], titulo)["status"] == "EM_ANALISE"
    ir(col, "#/dashboard")
    ir(col, "#/painel")
    item = col.locator("#painel-ch-lista li", has_text=chamado["protocolo"])
    item.wait_for()
    assert "Em análise" in item.inner_text(), item.inner_text()


def test_filtros_de_meus_chamados(pagina, colaborador):
    """US6 — filtros por status em Meus chamados mostram só o status escolhido."""
    titulo = f"E2E filtro {unico()}"
    entrar_por_api(pagina, colaborador["api"].tokens, "#/painel")
    _abrir_chamado_ti(pagina, titulo)
    protocolo = _meu_chamado(colaborador["api"], titulo)["protocolo"]
    ir(pagina, "#/painel")
    lista = pagina.locator("#painel-ch-lista")
    lista.locator("li", has_text=protocolo).wait_for()
    filtros = pagina.locator('[data-filter-group="painel-ch"] [data-filter]')
    for i in range(filtros.count()):
        botao = filtros.nth(i)
        botao.click()
        assert botao.get_attribute("aria-pressed") == "true"
        valor = botao.get_attribute("data-filter")
        tem = lista.locator("li", has_text=protocolo).count() > 0
        if valor in ("todos", "todas", "", "ABERTO", "abertos"):
            assert tem, f"filtro {valor!r} escondeu o chamado aberto"
        elif valor in ("CONCLUIDO", "concluidos", "EM_ANALISE", "em_analise"):
            assert not tem, f"filtro {valor!r} mostrou um chamado aberto"


def test_evento_adverso_anonimo_fora_de_meus_chamados(pagina, colaborador):
    """US6.3 — relato anônimo é aceito e não aparece em Meus chamados do autor."""
    titulo = f"E2E adverso {unico()}"
    entrar_por_api(pagina, colaborador["api"].tokens, "#/painel")
    pagina.evaluate("App.openChamadoPanel('evento-adverso')")
    p = painel(pagina)
    p.locator("input[name=titulo]").fill(titulo)
    p.locator("select[name=setor_responsavel_id]").select_option(index=1)
    p.locator("input[name=local]").fill("UTI Adulto, leito 12")
    p.locator("textarea[name=descricao]").fill("Relato anônimo de teste automatizado E2E.")
    p.locator("input[name=anonimo]").check()
    with pagina.expect_response(lambda r: r.url.rstrip("/").endswith("/chamados") and r.request.method == "POST") as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status in (200, 201)
    assert _meu_chamado(colaborador["api"], titulo) is None, "relato anônimo aparece em Meus chamados (API)"
    ir(pagina, "#/dashboard")
    ir(pagina, "#/painel")
    pagina.locator("#painel-ch-lista").wait_for()
    pagina.wait_for_function("() => !/Carregando/.test(document.getElementById('painel-ch-lista').textContent)")
    assert titulo not in pagina.inner_text("#painel-ch-lista")


def test_formulario_de_chamado_barra_campos_invalidos(pagina, colaborador):
    """US6.4 — título curto ou descrição curta não são enviados."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/painel")
    enviados = []
    pagina.on("request", lambda r: r.url.rstrip("/").endswith("/chamados") and r.method == "POST" and enviados.append(1))
    pagina.evaluate("App.openChamadoPanel('ti')")
    p = painel(pagina)
    p.locator("input[name=titulo]").fill("ab")
    p.locator("input[name=local]").fill("Sala 1")
    p.locator("textarea[name=descricao]").fill("curta")
    p.locator("button[type=submit]").click()
    pagina.wait_for_timeout(800)
    assert not enviados, "formulário inválido foi enviado"
    # Não depende da validação nativa (o Safari não aplica minlength em <textarea>): é o código da Intranet que barra.
    assert p.locator("input[name=titulo]").get_attribute("aria-invalid") is not None
    aviso = toast(pagina)
    assert aviso == "Título precisa de pelo menos 3 caracteres.", aviso
    assert pagina.evaluate("document.activeElement?.name") == "titulo", "o foco não foi para o campo com problema"
    p.locator("input[name=titulo]").fill("Impressora parada")
    p.locator("button[type=submit]").click()
    pagina.wait_for_function("() => /Descrição precisa de pelo menos 10 caracteres/.test(document.getElementById('toast')?.textContent || '')")
    pagina.wait_for_timeout(500)
    assert not enviados, "descrição curta foi enviada"


def test_admin_assume_chamado(abrir, colaborador, admin_api):
    """US6.2 — "Assumir chamado" na fila torna o ADMIN responsável, sem erro de JS."""
    titulo = f"E2E assumir {unico()}"
    colaborador["api"].post("/chamados", {"tipo": "TI", "titulo": titulo, "categoria": "Outro", "local": "Sala 3",
                                          "prioridade": "MEDIA", "descricao": "Teste automatizado E2E de assumir chamado."})
    chamado = _meu_chamado(colaborador["api"], titulo)
    adm = abrir("desktop")
    entrar_por_api(adm, admin_api.tokens, "#/admin/chamados")
    adm.fill("#ch-busca", chamado["protocolo"])
    adm.locator(f'#ch-rows tr[data-id="{chamado["id"]}"] [data-action="chamado-abrir"]').click()
    p = painel(adm)
    with adm.expect_response(lambda r: r.url.endswith(f"/chamados/{chamado['id']}/assumir"), timeout=5000) as rr:
        p.locator('[data-action="chamado-assumir"]').click()
    assert rr.value.status == 200
    assert "assumido" in toast(adm).lower()
    eu = admin_api.get("/auth/me")
    salvo = next(c for c in admin_api.itens(f"/chamados?q={chamado['protocolo']}") if c["id"] == chamado["id"])
    assert salvo["responsavel_id"] == eu["id"], salvo
    painel(adm).locator('form[data-form="chamado-admin"]').wait_for()
    assert painel(adm).locator('[data-action="chamado-assumir"]').count() == 0, "botão Assumir continua no painel"
    linha = adm.locator(f'#ch-rows tr[data-id="{chamado["id"]}"]')
    adm.wait_for_function("([id, nome]) => (document.querySelector(`#ch-rows tr[data-id='${id}']`)?.textContent || '').includes(nome)",
                          arg=[chamado["id"], eu["nome"]])
    assert eu["nome"] in linha.inner_text()
