"""Parte 12 — Teste visual: conteúdo cortado e comparação com a referência aprovada (spec 006, FR-010).

A referência fica em e2e/visual/referencia/<navegador>/. Na primeira execução ela é criada e o teste é pulado;
apague o PNG de uma tela para aprovar uma mudança visual intencional.
"""
import io
import os
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from apoio.telas import ROTAS_ADMIN, ROTAS_COLABORADOR, ROTAS_PUBLICAS, entrar_por_api, ir, nome_arquivo

pytestmark = pytest.mark.parte12

REFERENCIA = Path(__file__).resolve().parent.parent / "visual" / "referencia"
LIMITE = float(os.environ.get("E2E_VISUAL_LIMITE", "0.01"))  # fração de pixels diferentes aceita

# Texto escondido na vertical por overflow:hidden, sem ser corte intencional (reticências, line-clamp, "ver mais").
CORTADOS = """() => {
  const ruins = [];
  for (const e of document.querySelectorAll('#app *')) {
    const s = getComputedStyle(e);
    if (!/(hidden|clip)/.test(s.overflowY) || !e.offsetParent) continue;
    if (s.webkitLineClamp !== 'none' && s.webkitLineClamp !== '' || s.textOverflow === 'ellipsis') continue;
    if (e.matches('.abre-mouse, .abre-linha, [class*=truncate], [class*=clamp], .ev-carrossel-trilho, .ev-carrossel-janela, .dash-aviso-texto')) continue;  // prévias que abrem no hover/foco
    // Acordeão fechado de propósito (botão com aria-expanded="false" dentro ou acima).
    if (e.querySelector(':scope > [aria-expanded="false"]') || e.closest('[aria-expanded="false"]')) continue;
    const r = e.getBoundingClientRect();
    if (r.height < 8) continue;
    const rolavelEntre = (f) => { for (let x = f.parentElement; x && x !== e; x = x.parentElement)
                                    if (/(auto|scroll)/.test(getComputedStyle(x).overflowY)) return true; return false; };
    for (const f of e.querySelectorAll('*')) {
      if (!f.childNodes.length || ![...f.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
      if (rolavelEntre(f)) continue;  // dá para chegar rolando (ex.: menu lateral)
      const x = f.getBoundingClientRect();
      if (!x.height || getComputedStyle(f).visibility === 'hidden') continue;
      if (x.top < r.top - 2 || x.bottom > r.bottom + 2) {
        ruins.push(`${e.tagName.toLowerCase()}.${[...e.classList].slice(0, 3).join('.')} esconde "${f.textContent.trim().slice(0, 40)}"`);
        break;
      }
    }
  }
  return [...new Set(ruins)];
}"""


def _sessao(perfil, admin_api, colaborador):
    if perfil == "visitante":
        return None, ROTAS_PUBLICAS
    return (admin_api if perfil == "admin" else colaborador["api"]).tokens, (ROTAS_ADMIN if perfil == "admin" else ROTAS_COLABORADOR)


def _abrir_sessao(pg, tokens):
    if tokens:
        entrar_por_api(pg, tokens)
    else:
        ir(pg, "#/dashboard")


@pytest.mark.parametrize("tamanho", ["celular", "desktop"])
@pytest.mark.parametrize("perfil", ["visitante", "colaborador", "admin"])
def test_nada_cortado(abrir, capturar, admin_api, colaborador, perfil, tamanho):
    """FR-010 — nenhuma tela esconde texto por falta de espaço (cartões com altura fixa, etc.)."""
    pg = abrir(tamanho)
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    _abrir_sessao(pg, tokens)
    falhas = []
    for rota in rotas:
        ir(pg, rota)
        cortados = pg.evaluate(CORTADOS)
        if cortados:
            falhas += [f"{rota}: {c}" for c in cortados]
            capturar(pg, "cortado_" + nome_arquivo(rota))
    assert not falhas, f"{len(falhas)} texto(s) cortado(s):\n" + "\n".join(falhas)


TELAS_VISUAIS = [("visitante", "#/dashboard"), ("visitante", "#/faq"), ("colaborador", "#/painel"), ("colaborador", "#/agenda"),
                 ("colaborador", "#/perfil"), ("admin", "#/admin/usuarios"), ("admin", "#/admin/chamados")]


@pytest.mark.parametrize("tema", ["light", "dark"])
@pytest.mark.parametrize("tamanho", ["celular", "desktop"])
@pytest.mark.parametrize("perfil,rota", TELAS_VISUAIS)
def test_igual_a_referencia(abrir, request, admin_api, colaborador, perfil, rota, tamanho, tema):
    """FR-010 — a tela continua igual à referência aprovada (dados variáveis mascarados)."""
    pg = abrir(tamanho, tema)
    tokens, _ = _sessao(perfil, admin_api, colaborador)
    _abrir_sessao(pg, tokens)
    pg.evaluate("t => { App.state.theme = t; App.applyTheme(); }", "dark" if tema == "dark" else "light")
    ir(pg, rota)
    pg.wait_for_timeout(600)
    # Dados que mudam a cada execução ou vêm de fora: datas, nomes de teste, fotos, carrossel, contadores, lista de linhas.
    mascaras = [pg.locator(s) for s in ("img", ".ev-carrossel", "#app table tbody", "#app ul", "#app ol", "time", ".badge",
                                         "#painel-resumo", "[aria-live]", "header .avatar-soft", "#toast", ".painel-conta", "#ch-stats", "[data-action=open-notif] span",
                                         ".painel-progresso", "[data-filter] span", ".painel-item",
                                         ".card .text-3xl + span", ".card .text-3xl", ".nav-count",
                                         "#ag-titulo", "#ag-data")]  # dia de hoje na Agenda
    imagem = pg.screenshot(full_page=False, animations="disabled", mask=mascaras, mask_color="#888888")
    motor = request.config.getoption("--navegador")
    arq = REFERENCIA / motor / f"{perfil}_{nome_arquivo(rota)}_{tamanho}_{tema}.png"
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_bytes(imagem)
        pytest.skip(f"referência criada: {arq.name} (confira e aprove)")
    atual, ref = Image.open(io.BytesIO(imagem)).convert("RGB"), Image.open(arq).convert("RGB")
    if atual.size != ref.size:
        pytest.fail(f"tamanho mudou: {ref.size} → {atual.size}")
    dif = ImageChops.difference(atual, ref).convert("L").point(lambda v: 255 if v > 24 else 0)
    fracao = sum(1 for v in dif.getdata() if v) / (atual.size[0] * atual.size[1])
    if fracao > LIMITE:
        pasta = request.config._e2e["pasta"] / "capturas"
        base = f"visual_{perfil}_{nome_arquivo(rota)}_{tamanho}_{tema}"
        atual.save(pasta / f"{base}_atual.png")
        dif.save(pasta / f"{base}_diferenca.png")
        request.node.__dict__.setdefault("_capturas", []).extend([f"{base}_atual.png", f"{base}_diferenca.png"])
        pytest.fail(f"{fracao:.1%} da tela mudou em relação à referência ({arq.name})")


@pytest.mark.parametrize("tema", ["light", "dark"])
@pytest.mark.parametrize("tamanho", ["celular", "desktop"])
@pytest.mark.parametrize("perfil", ["visitante", "colaborador", "admin"])
def test_css_estatico_igual_a_cdn(abrir, admin_api, colaborador, request, perfil, tamanho, tema):
    """D-006/T013 — com o CSS estático, o estilo calculado de cada elemento é o mesmo que com a antiga CDN."""
    if request.config.getoption("--navegador") == "webkit":
        # No WebKit, com a CSS injetada depois pela CDN, a 1ª linha da grade de Acessos rápidos fica 16 px mais alta
        # (88 → 104) com todos os estilos calculados iguais; com o CSS estático o WebKit fica igual ao Firefox (88).
        # A prova de equivalência vale no Chromium e no Firefox, onde CDN e CSS estático dão o mesmo resultado.
        pytest.skip("equivalência provada no Chromium e no Firefox; ver comentário")
    from apoio.estilo import diferencas, retrato, usar_cdn
    tokens, rotas = _sessao(perfil, admin_api, colaborador)
    estatico, cdn = abrir(tamanho, tema), abrir(tamanho, tema)
    usar_cdn(cdn)
    falhas = []
    for pg in (estatico, cdn):
        # sem troca automática do carrossel: ela avança em momentos diferentes nas duas páginas e só muda o slide visível
        pg.emulate_media(reduced_motion="reduce")
        _abrir_sessao(pg, tokens)
        pg.evaluate("t => { App.state.theme = t; App.applyTheme(); }", tema)
    for rota in rotas:
        for pg in (estatico, cdn):
            ir(pg, rota)
        cdn.wait_for_function("() => [...document.querySelectorAll('style')].some(s => s.textContent.includes('--tw-'))")
        cdn.wait_for_timeout(400)  # a CDN regenera o CSS a cada mudança do DOM
        for pg in (estatico, cdn):  # quebra de linha e largura mínima dos campos dependem da fonte: mede só com todas carregadas
            pg.evaluate("() => Promise.allSettled([...document.fonts].map(f => f.load())).then(() => document.fonts.ready).then(() => true)")
        dif = diferencas(retrato(estatico), retrato(cdn))
        falhas += [f"{rota}: {d}" for d in dif]
    for pg in (estatico, cdn):
        pg.problemas[:] = [p for p in pg.problemas if "cdn.tailwindcss.com should not be used" not in p]
    assert not falhas, f"{len(falhas)} diferença(s) de estilo:\n" + "\n".join(falhas[:40])


@pytest.mark.parametrize("largura", [360, 390, 412])
def test_pausar_carrossel_livre_no_celular(navegador, cfg, largura):
    """US7/FR-016 — com o carrossel encostado no pé da tela, o botão flutuante não cobre o "pausar" (WCAG 2.2.2)."""
    ctx = navegador.new_context(viewport={"width": largura, "height": 760}, locale="pt-BR")
    pg = ctx.new_page()
    pg.base_front = cfg["front"]
    try:
        ir(pg, "#/dashboard")
        pg.locator("[data-carrossel-pausa]").wait_for()
        # Pior caso: o pé do carrossel no pé da janela, onde fica o botão flutuante.
        pg.evaluate("() => { const r = document.querySelector('.ev-carrossel').getBoundingClientRect(); scrollBy(0, r.bottom - innerHeight + 8); }")
        pg.wait_for_timeout(300)
        sobreposto = pg.evaluate("""() => { const a = document.querySelector('[data-carrossel-pausa]').getBoundingClientRect();
            const f = document.querySelector('[data-action=toggle-fab]')?.getBoundingClientRect();
            return !!f && !(a.right <= f.left || a.left >= f.right || a.bottom <= f.top || a.top >= f.bottom); }""")
        assert not sobreposto, "o botão flutuante cobre o botão de pausar o carrossel"
        centro = pg.evaluate("() => { const a = document.querySelector('[data-carrossel-pausa]').getBoundingClientRect(); return [a.x + a.width / 2, a.y + a.height / 2]; }")
        assert pg.evaluate("([x, y]) => document.elementFromPoint(x, y)?.closest('[data-carrossel-pausa]') !== null", centro), \
            "o centro do botão de pausar está coberto por outro elemento"
    finally:
        ctx.close()
