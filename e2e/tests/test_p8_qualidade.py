"""Parte 8 — Qualidade transversal: erros, celular, acessibilidade básica e tema escuro (US8)."""
import pytest

from apoio.api import senha_forte, setor_comum, unico
from apoio.telas import (ROTAS_ADMIN, ROTAS_COLABORADOR, culpados_rolagem, entrar_por_api, hash_atual, ir, nome_arquivo,
                         painel, rolagem_horizontal, texto_quebrado)

pytestmark = pytest.mark.parte8

SEM_NOME_ACESSIVEL = """() => {
  const visivel = (e) => e.offsetParent !== null && getComputedStyle(e).visibility !== 'hidden';
  const nome = (e) => (e.getAttribute('aria-label') || '').trim()
    || (e.getAttribute('aria-labelledby') || '').split(/\\s+/).map(id => document.getElementById(id)?.textContent || '').join('').trim()
    || (e.id && document.querySelector(`label[for="${CSS.escape(e.id)}"]`)?.textContent.trim())
    || e.closest('label')?.textContent.trim()
    || (e.getAttribute('title') || '').trim();
  const desc = (e) => `${e.tagName.toLowerCase()}[${e.type || ''}]#${e.id || (e.dataset.searchInput !== undefined ? 'busca-do-topo' : '-')}`;
  const sem = [...document.querySelectorAll('#app input:not([type=hidden]), #app select, #app textarea')].filter(visivel).filter(e => !nome(e));
  // O navegador usa o placeholder como nome de último recurso: separado, porque some ao digitar (D-003).
  return { semNada: sem.filter(e => !(e.placeholder || '').trim()).map(desc), soPlaceholder: sem.filter(e => (e.placeholder || '').trim()).map(desc) };
}"""

CONTRASTE_BAIXO = """() => {
  const rgb = (c) => (c.match(/[\\d.]+/g) || []).map(Number);
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
                               return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const fundo = (e) => { for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x);
      if (s.backgroundImage && s.backgroundImage !== 'none') return null;          // imagem/gradiente: não dá para medir
      const c = rgb(s.backgroundColor); if (c.length >= 3 && (c[3] === undefined || c[3] > 0.9)) return c.slice(0, 3); }
    return rgb(getComputedStyle(document.body).backgroundColor).slice(0, 3); };
  const ruins = [];
  for (const e of document.querySelectorAll('#app h1, #app h2, #app h3, #app p')) {
    if (!e.offsetParent || !e.textContent.trim() || e.closest('#side-panel')) continue;
    const s = getComputedStyle(e), bg = fundo(e); if (!bg) continue;
    const fg = rgb(s.color); if (fg[3] !== undefined && fg[3] < 0.9) continue;
    const [a, b] = [lum(fg.slice(0, 3)), lum(bg)].sort((x, y) => y - x), razao = (a + 0.05) / (b + 0.05);
    const grande = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700);
    if (razao < (grande ? 3 : 4.5)) ruins.push(`${razao.toFixed(2)}:1 <${e.tagName.toLowerCase()}> "${e.textContent.trim().slice(0, 50)}"`);
  }
  return ruins;
}"""


def _sessao(perfil, admin_api, colaborador):
    return (admin_api if perfil == "admin" else colaborador["api"]).tokens, ROTAS_ADMIN if perfil == "admin" else ROTAS_COLABORADOR


@pytest.mark.parametrize("tamanho", ["desktop", "celular"])
@pytest.mark.parametrize("perfil", ["admin", "colaborador"])
def test_todas_as_telas_sem_erro(abrir, capturar, admin_api, colaborador, perfil, tamanho):
    """US8.1 — todas as telas: sem erro de JS/console/5xx, sem texto quebrado, celular sem rolagem horizontal."""
    pg = abrir(tamanho)
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    entrar_por_api(pg, tokens)
    falhas = []
    for rota in rotas:
        ir(pg, rota)
        if not hash_atual(pg).startswith(rota):
            falhas.append(f"{rota}: foi para {hash_atual(pg)}")
        if texto_quebrado(pg):
            falhas.append(f"{rota}: texto quebrado {texto_quebrado(pg)}")
        if tamanho == "celular" and rolagem_horizontal(pg) > 1:
            falhas.append(f"{rota}: rolagem horizontal de {rolagem_horizontal(pg)}px por {culpados_rolagem(pg)[:4]}")
        capturar(pg, nome_arquivo(rota))
    assert not falhas, "\n".join(falhas)


def test_painel_lateral_foco_e_esc(pagina, colaborador):
    """US8.2 — o painel lateral recebe o foco, fecha com Esc e devolve o foco a quem o abriu."""
    entrar_por_api(pagina, colaborador["api"].tokens, "#/dashboard")
    sino = pagina.locator('[data-action="open-notif"]').first
    sino.focus()
    pagina.keyboard.press("Enter")
    painel(pagina)
    pagina.wait_for_function("() => document.getElementById('side-panel').contains(document.activeElement)")
    assert pagina.get_attribute("#side-panel .panel-body", "role") == "dialog"
    pagina.keyboard.press("Escape")
    pagina.wait_for_function("() => !document.getElementById('side-panel').classList.contains('open')")
    assert pagina.evaluate("document.activeElement?.dataset?.action") == "open-notif", "foco não voltou ao sino"


def _campos_sem_rotulo(pg, rotas) -> tuple[list[str], set[str]]:
    sem_nada, so_placeholder = [], set()
    for rota in rotas:
        ir(pg, rota)
        r = pg.evaluate(SEM_NOME_ACESSIVEL)
        sem_nada += [f"{rota}: {c}" for c in r["semNada"]]
        so_placeholder |= set(r["soPlaceholder"])
    return sem_nada, so_placeholder


@pytest.mark.parametrize("perfil", ["admin", "colaborador"])
def test_campos_tem_nome_acessivel(pagina, admin_api, colaborador, perfil):
    """US8.3 — nenhum campo visível fica sem nome acessível (nem rótulo, nem aria-label, nem placeholder)."""
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    entrar_por_api(pagina, tokens)
    sem_nada, _ = _campos_sem_rotulo(pagina, rotas)
    assert not sem_nada, f"{len(sem_nada)} campo(s) sem nome acessível:\n" + "\n".join(sem_nada)


def test_buscas_tem_rotulo(pagina, admin_api):
    """US8.3 (WCAG 3.3.2) — campos de busca têm rótulo próprio, não só placeholder."""
    entrar_por_api(pagina, admin_api.tokens)
    _, so_placeholder = _campos_sem_rotulo(pagina, ROTAS_ADMIN)
    assert not so_placeholder, "campos só com placeholder: " + ", ".join(sorted(so_placeholder))


@pytest.mark.parametrize("perfil", ["admin", "colaborador"])
def test_tema_escuro_contraste(abrir, capturar, admin_api, colaborador, perfil):
    """US8.4 — no tema escuro, títulos e parágrafos da área principal têm contraste ≥ 4,5:1 (3:1 texto grande)."""
    pg = abrir("desktop")
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    entrar_por_api(pg, tokens)
    pg.click('[data-action="open-theme"]')
    pg.click('[data-tema="dark"]')
    pg.wait_for_function("() => document.documentElement.classList.contains('dark')")
    falhas = []
    try:
        for rota in rotas:
            ir(pg, rota)
            ruins = pg.evaluate(CONTRASTE_BAIXO)
            if ruins:
                falhas += [f"{rota}: {r}" for r in ruins]
                capturar(pg, "escuro_" + nome_arquivo(rota))
    finally:
        pg.click('[data-action="open-theme"]')
        pg.click('[data-tema="light"]')
    assert not falhas, f"{len(falhas)} texto(s) com contraste baixo no tema escuro:\n" + "\n".join(falhas)


@pytest.mark.parametrize("largura", [360, 412])
def test_paginacao_cabe_no_celular(navegador, capturar, admin_api, request, largura):
    """US2/FR-002 — com 8+ páginas (≥ 60 usuários), a lista cabe em 360–412 px e navega até a última página."""
    ativos = [u for u in admin_api.itens("/usuarios") if u.get("ativo", True)]
    setor = setor_comum(admin_api)
    for _ in range(max(0, 60 - len(ativos))):
        tag = unico()  # com senha: o cadastro sem senha esbarra no D-004
        admin_api.post("/auth/register", {"nome": f"E2E Pag {tag}", "email": f"e2e-pag-{tag}@example.com",
                                          "senha": senha_forte(), "setor_id": setor["id"], "perfil": "COLABORADOR"})
    ctx = navegador.new_context(viewport={"width": largura, "height": 800}, locale="pt-BR")
    pg = ctx.new_page()
    pg.base_front = request.getfixturevalue("cfg")["front"]
    try:
        entrar_por_api(pg, admin_api.tokens, "#/admin/usuarios")
        excesso = rolagem_horizontal(pg)
        if excesso > 1:
            capturar(pg, f"paginacao_{largura}")
        assert excesso <= 1, f"rolagem horizontal de {excesso}px por {culpados_rolagem(pg)[:6]}"
        atual = pg.locator('#us-pager [aria-current="page"]')
        total = int(atual.inner_text().split("/")[1])
        assert total >= 8, f"só {total} páginas"
        pg.click('#us-pager [data-pg="last"]')
        assert atual.inner_text().strip() == f"{total} / {total}"
        assert pg.locator('#us-pager [data-pg="next"]').is_disabled()
        pg.click('#us-pager [data-pg="first"]')
        assert atual.inner_text().strip() == f"1 / {total}"
        assert rolagem_horizontal(pg) <= 1
    finally:
        ctx.close()


@pytest.mark.parametrize("largura", [320, 412])
@pytest.mark.parametrize("perfil", ["admin", "colaborador"])
def test_texto_ampliado_sem_rolagem_lateral(navegador, capturar, admin_api, colaborador, request, perfil, largura):
    """D-017 (WCAG 1.4.10) — com "Tamanho do texto" em 200% nas Configurações, nenhuma tela rola para o lado no celular."""
    api = admin_api if perfil == "admin" else colaborador["api"]
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    api.put("/auth/me/preferencias", {"texto": 200})
    ctx = navegador.new_context(viewport={"width": largura, "height": 800}, locale="pt-BR")
    pg = ctx.new_page()
    pg.base_front = request.getfixturevalue("cfg")["front"]
    falhas = []
    try:
        entrar_por_api(pg, tokens)
        assert pg.evaluate("document.documentElement.dataset.texto") == "200"
        for rota in rotas:
            ir(pg, rota)
            excesso = rolagem_horizontal(pg)
            if excesso > 1:
                falhas.append(f"{rota}: rolagem horizontal de {excesso}px por {culpados_rolagem(pg)[:4]}")
                capturar(pg, f"texto200_{largura}_{nome_arquivo(rota)}")
    finally:
        api.put("/auth/me/preferencias", {"texto": None})
        ctx.close()
    assert not falhas, "\n".join(falhas)
