"""Parte 7 — Administração (US7)."""
from datetime import datetime, timedelta

import pytest

from apoio.api import ApiErro, unico
from apoio.telas import entrar_por_api, esperar_toast_sumir, ir, linha_usuario, painel, toast

pytestmark = pytest.mark.parte7


@pytest.fixture
def admin(pagina, admin_api):
    entrar_por_api(pagina, admin_api.tokens, "#/dashboard")
    return pagina


def _confirmar(pg):
    pg.locator('[data-action="confirm-yes"]').click()


# D-004 faz o cadastro pela tela falhar em ~26% das vezes; o teste determinístico do defeito está abaixo.
@pytest.mark.xfail(strict=False, reason="D-004: senha escondida do cadastro sem senha às vezes viola a senha forte (500)")
def test_usuario_criar_editar_desativar_reativar(admin, admin_api):
    """US7.1 — usuário criado pela tela, editado, desativado e reativado, com os selos certos."""
    tag = unico()
    email, nome = f"e2e-p7-{tag}@example.com", f"E2E P7 Tela {tag}"
    ir(admin, "#/admin/usuarios")
    admin.locator('button[data-action="open-usuario"]:not([data-id])').click()
    p = painel(admin)
    p.locator("input[name=nome]").fill(nome)
    p.locator("input[name=email]").fill(email)
    p.locator("input[name=cargo]").fill("Analista E2E")
    with admin.expect_response(lambda r: "/auth/register" in r.url) as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status == 201, rr.value.status
    linha = linha_usuario(admin, email)
    assert "Ativo" in linha.inner_text()

    linha.locator('[data-action="open-usuario"]').click()
    p = painel(admin)
    p.locator("input[name=cargo]").fill("Coordenador E2E")
    p.locator("button[type=submit]").click()
    toast(admin)
    esperar_toast_sumir(admin)
    assert "Coordenador E2E" in linha_usuario(admin, email).inner_text()

    linha_usuario(admin, email).locator('[data-action="deactivate-usuario"]').click()
    _confirmar(admin)
    admin.wait_for_function("e => [...document.querySelectorAll('tr.user-row')].some(t => t.textContent.includes(e) && t.dataset.status === 'Inativo')",
                            arg=email)
    usuario = next(u for u in admin_api.itens("/usuarios?incluir_inativos=true") if u["email"] == email)
    assert not usuario.get("ativo", True), usuario
    esperar_toast_sumir(admin)

    linha_usuario(admin, email).locator('[data-action="reactivate-usuario"]').click()
    _confirmar(admin)
    admin.wait_for_function("e => [...document.querySelectorAll('tr.user-row')].some(t => t.textContent.includes(e) && t.dataset.status === 'Ativo')",
                            arg=email)


def test_aviso_publicado_aparece_para_colaborador(admin, colaborador):
    """US7.2 — aviso criado e publicado pelo ADMIN aparece no mural do colaborador."""
    titulo = f"E2E aviso {unico()}"
    ir(admin, "#/admin/noticias/nova")
    admin.locator("#nt-salvar:not([disabled])").wait_for()
    admin.fill("#nt-titulo", titulo)
    admin.fill("#nt-corpo", "Conteúdo do aviso criado pelo teste automatizado E2E.")
    if admin.locator('#nt-modos [data-modo="publicar"]').count():
        admin.click('#nt-modos [data-modo="publicar"]')
    with admin.expect_response(lambda r: "/avisos" in r.url and r.request.method == "POST") as rr:
        admin.click("#nt-salvar")
    assert rr.value.status in (200, 201), rr.value.status
    assert any(a["titulo"] == titulo for a in colaborador["api"].itens("/avisos")), "colaborador não recebe o aviso"


def test_evento_publicado_aparece_para_colaborador(admin, colaborador):
    """US7.2 — evento criado pelo ADMIN aparece para o colaborador."""
    titulo = f"E2E evento {unico()}"
    amanha = datetime.now() + timedelta(days=2)
    ir(admin, "#/admin/eventos/novo")
    admin.locator("#ev-salvar:not([disabled])").wait_for()
    admin.fill("#ev-titulo", titulo)
    admin.fill("#ev-desc", "Evento criado pelo teste automatizado E2E.")
    admin.fill("#ev-local", "Auditório E2E")
    admin.fill("#ev-categoria", "Treinamento")
    admin.fill("#ev-org", "Equipe E2E")
    for campo, quando in (("#ev-inicio", amanha.replace(hour=10, minute=0)), ("#ev-fim", amanha.replace(hour=12, minute=0))):
        tipo = admin.get_attribute(campo, "type")
        admin.fill(campo, quando.strftime("%Y-%m-%dT%H:%M" if tipo == "datetime-local" else "%Y-%m-%d"))
    try:
        with admin.expect_response(lambda r: "/eventos" in r.url and r.request.method == "POST") as rr:
            admin.click("#ev-salvar")
    except Exception:  # noqa: BLE001
        pytest.fail(f"evento não enviado; mensagem do formulário: {admin.inner_text('#ev-estado')!r}")
    assert rr.value.status in (200, 201), f"{rr.value.status}: {rr.value.text()[:300]}"
    assert any(e["titulo"] == titulo for e in colaborador["api"].itens("/eventos")), "colaborador não vê o evento"


def test_faq_nova_aparece_para_colaborador(admin, colaborador):
    """US7.2 — pergunta de FAQ criada pelo ADMIN aparece no FAQ do colaborador."""
    pergunta = f"E2E pergunta {unico()}?"
    ir(admin, "#/admin/faqs")
    admin.click('[data-action="open-faq-nova"]')
    p = painel(admin)
    p.locator("input[name=pergunta]").fill(pergunta)
    p.locator("textarea[name=resposta]").fill("Resposta do teste automatizado E2E.")
    p.locator("input[name=categoria]").fill("ti")
    with admin.expect_response(lambda r: "/faq" in r.url and r.request.method == "POST") as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status in (200, 201), rr.value.status
    assert any(f["pergunta"] == pergunta for f in colaborador["api"].itens("/faqs")), "colaborador não vê a pergunta"


def test_setor_ramal_invalido_e_valido(admin, admin_api):
    """US7.3 — ramal com letra é barrado; ramal só com números salva o setor."""
    nome = f"E2E Setor {unico()}"
    ir(admin, "#/admin/usuarios")
    admin.locator('button[data-action="open-setor"]:not([data-id])').click()
    p = painel(admin)
    p.locator("input[name=nome]").fill(nome)
    p.locator("input[name=ramal]").fill("12a")
    enviados = []
    admin.on("request", lambda r: r.url.rstrip("/").endswith("/setores") and r.method == "POST" and enviados.append(1))
    p.locator("button[type=submit]").click()
    admin.wait_for_timeout(600)
    assert not enviados, "ramal inválido foi enviado"
    assert p.locator("input[name=ramal]:invalid").count() == 1
    p.locator("input[name=ramal]").fill("4321")
    with admin.expect_response(lambda r: r.url.rstrip("/").endswith("/setores") and r.request.method == "POST") as rr:
        p.locator("button[type=submit]").click()
    assert rr.value.status == 201
    assert any(s["nome"] == nome and s["ramal"] == "4321" for s in admin_api.itens("/setores"))


@pytest.mark.parametrize("rota", ["#/admin/indicadores", "#/admin/auditoria", "#/admin/acessos", "#/admin/funcionalidades",
                                  "#/admin/validades", "#/admin/importacao", "#/admin/treinamentos", "#/admin/calendario"])
def test_telas_de_gestao_carregam_dados(admin, rota):
    """US7.4 — telas de gestão carregam conteúdo (sem "Carregando…" preso nem erro)."""
    ir(admin, rota)
    admin.wait_for_function("() => !/Carregando…|Não foi possível carregar/.test(document.getElementById('app').innerText)",
                            timeout=10000)
    assert len(admin.inner_text("#app").strip()) > 200


def test_auditoria_registra_acoes(admin, admin_api):
    """US7.4 — a auditoria lista ações feitas nesta execução (ex.: setor criado)."""
    nome = f"E2E Audit {unico()}"
    criado = admin_api.post("/setores", {"nome": nome, "ramal": "5432"})
    ir(admin, "#/admin/auditoria")
    admin.wait_for_function("() => !/Carregando/.test(document.getElementById('app').innerText)")
    texto = admin.inner_text("#app")
    assert "setor" in texto.lower(), "auditoria sem registros de setor"
    assert str(criado["id"]) in texto or nome in texto, "a criação do setor desta execução não aparece na auditoria"


@pytest.mark.xfail(strict=True, reason="D-004: senha escondida gerada por token_urlsafe viola a senha forte em ~26% dos casos")
def test_cadastro_sem_senha_nunca_falha(admin_api):
    """US7.1 — o ADMIN cadastra 30 pessoas sem senha (convite de ativação) e nenhuma dá erro."""
    erros = []
    for i in range(30):
        tag = unico()
        try:
            admin_api.post("/auth/register", {"nome": f"E2E D004 {tag}", "email": f"e2e-d004-{tag}@example.com",
                                              "setor_id": admin_api.itens("/setores")[0]["id"], "perfil": "COLABORADOR"})
        except ApiErro as e:
            erros.append(e.status)
    assert not erros, f"{len(erros)} de 30 cadastros falharam: {erros}"


@pytest.mark.xfail(strict=True, reason="D-004: a importação por planilha usa a mesma senha escondida e falha com 500")
def test_importacao_de_planilha_grava(admin_api):
    """US7.1 — importar uma planilha de 8 pessoas (simular=false) grava todas."""
    import json
    import urllib.request
    tag = unico()
    csv = "nome;email;setor\n" + "".join(f"E2E Import {tag} {i};e2e-imp-{tag}-{i}@example.com;{admin_api.itens('/setores')[0]['nome']}\n"
                                         for i in range(8))
    limite = "----e2e"
    corpo = (f"--{limite}\r\nContent-Disposition: form-data; name=\"arquivo\"; filename=\"u.csv\"\r\nContent-Type: text/csv\r\n\r\n"
             f"{csv}\r\n--{limite}\r\nContent-Disposition: form-data; name=\"simular\"\r\n\r\nfalse\r\n--{limite}--\r\n").encode()
    pedido = urllib.request.Request(f"{admin_api.base}/usuarios/importacao", data=corpo, method="POST", headers={
        "Authorization": f"Bearer {admin_api.token}", "Content-Type": f"multipart/form-data; boundary={limite}"})
    try:
        with urllib.request.urlopen(pedido, timeout=60) as r:
            resposta = json.loads(r.read())
    except urllib.error.HTTPError as e:
        pytest.fail(f"importação respondeu {e.code}: {e.read()[:200]!r}")
    assert resposta.get("criados") == 8, resposta
