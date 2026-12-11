"""Prova de que o CSS estático do Tailwind deixa as telas iguais à antiga CDN (spec 006, D-006/T013).

Abre a mesma tela duas vezes, com o CSS estático e com a CDN injetada no lugar (mesma config), e compara o estilo
calculado de todos os elementos. Números podem diferir em até 2 unidades (arredondamento de cor entre CDN e CLI).
"""
import re

NUMERO = re.compile(r"-?\d+(?:\.\d+)?")


def _igual(x: str, y: str) -> bool:
    if x == y:
        return True
    if NUMERO.sub("#", x) != NUMERO.sub("#", y):
        return False
    return all(abs(float(a) - float(b)) <= 2 for a, b in zip(NUMERO.findall(x), NUMERO.findall(y)))

CONFIG = """{ darkMode: 'class', theme: { extend: {
  colors: { wine: { DEFAULT:'#8E1B2E', 50:'#FCE9ED', 100:'#F7D6DD', 600:'#8E1B2E', 700:'#6E0F22', 800:'#5A0C1C' },
            crimson: { DEFAULT:'#C8102E', 500:'#C8102E' } },
  fontFamily: { sans:['Public Sans','system-ui','sans-serif'] } } } }"""

# A CDN injeta o CSS dela no fim do <head>, como fazia antes; o documento continua vindo do servidor local
# (reescrever o index.html pela interceptação faz o Chrome bloquear as chamadas ao localhost).
INICIO_CDN = """document.addEventListener('DOMContentLoaded', () => {
  const s = document.createElement('script'); s.src = 'https://cdn.tailwindcss.com/3.4.16';
  s.onload = () => { window.tailwind.config = %s; };
  document.head.appendChild(s);
});""" % CONFIG

PROPRIEDADES = ["display", "position", "color", "background-color", "background-image", "font-size", "font-weight",
                "font-family", "line-height", "text-decoration-line", "text-transform", "margin-top", "margin-right",
                "margin-bottom", "margin-left", "padding-top", "padding-right", "padding-bottom", "padding-left",
                "width", "height", "border-top-width", "border-top-color", "border-radius", "box-shadow", "opacity",
                "gap", "flex-direction", "justify-content", "align-items", "grid-template-columns", "overflow-x",
                "overflow-y", "visibility", "z-index", "max-width"]

# Elementos fixos na janela (menus, botão flutuante) dependem do tamanho útil da janela, que muda com barras de
# rolagem do navegador emulado, não do CSS: ficam fora da comparação.
RETRATO = """(props) => [...document.querySelectorAll('body *')].filter(e => !e.closest('#toast'))
  .filter(e => { for (let x = e; x && x !== document.body; x = x.parentElement) if (getComputedStyle(x).position === 'fixed') return false; return true; })
  .map(e => { const s = getComputedStyle(e); const id = e.id ? '#' + e.id : '';
    const r = e.getBoundingClientRect();
    return [e.tagName.toLowerCase() + id + '.' + [...e.classList].slice(0, 4).join('.'), props.map(p => s.getPropertyValue(p)),
            [r.x, r.y + scrollY, r.width, r.height].map(Math.round)]; })"""


def usar_cdn(pagina) -> None:
    """Esta página volta à antiga CDN: o CSS estático chega vazio e a CDN é carregada no lugar."""
    pagina.route("**/assets/css/tailwind.css", lambda r: r.fulfill(status=200, content_type="text/css", body=""))
    pagina.add_init_script(INICIO_CDN)
    pagina.cdn = True


def retrato(pagina) -> list:
    # Sem transições/animações: na página da CDN o CSS chega depois e as cores ainda estariam animando.
    pagina.evaluate("""() => { if (!document.getElementById('e2e-sem-animacao')) { const s = document.createElement('style');
        s.id = 'e2e-sem-animacao'; s.textContent = '*,*::before,*::after{transition:none!important;animation:none!important}';
        document.head.appendChild(s); } }""")
    pagina.wait_for_timeout(50)
    return pagina.evaluate(RETRATO, PROPRIEDADES)


def diferencas(a: list, b: list, limite: int = 15) -> list[str]:
    if len(a) != len(b):
        return [f"número de elementos diferente: {len(a)} x {len(b)}"]
    saida = []
    for (sel_a, val_a, caixa_a), (sel_b, val_b, caixa_b) in zip(a, b):
        if sel_a != sel_b:
            saida.append(f"estrutura diferente: {sel_a} x {sel_b}")
        else:
            mesma_caixa = all(abs(x - y) <= 2 for x, y in zip(caixa_a, caixa_b))
            if not mesma_caixa:
                saida.append(f"{sel_a} caixa (x, y, largura, altura): CDN={caixa_b} estático={caixa_a}")
            for p, x, y in zip(PROPRIEDADES, val_a, val_b):
                # Margem "auto" em flex é informada de jeitos diferentes; se a caixa desenhada é a mesma, não muda nada.
                if p.startswith("margin") and mesma_caixa:
                    continue
                if not _igual(x, y):
                    saida.append(f"{sel_a} {p}: CDN={y!r} estático={x!r}")
        if len(saida) >= limite:
            break
    return saida
