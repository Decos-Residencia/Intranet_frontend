"""Parte 9 — Varredura de acessibilidade WCAG 2.2 AA com axe-core em todas as telas (spec 006, FR-007)."""
import json

import pytest
from axe_playwright_python.sync_playwright import Axe

from apoio.telas import ROTAS_ADMIN, ROTAS_COLABORADOR, ROTAS_PUBLICAS, entrar_por_api, ir

pytestmark = pytest.mark.parte9

AXE = Axe()
REGRAS = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}}
GRAVES = ("critical", "serious")


def _varrer(pg, rotas: list[str]) -> list[dict]:
    achados = []
    for rota in rotas:
        ir(pg, rota)
        resultado = AXE.run(pg, options=REGRAS).response
        for v in resultado["violations"]:
            achados.append({"rota": rota, "regra": v["id"], "impacto": v["impact"], "ajuda": v["help"],
                            "alvos": [n["target"][0] if isinstance(n["target"][0], str) else str(n["target"][0])
                                      for n in v["nodes"][:5]], "ocorrencias": len(v["nodes"])})
    return achados


def _resumo(achados: list[dict]) -> str:
    por_regra: dict[str, dict] = {}
    for a in achados:
        r = por_regra.setdefault(a["regra"], {"impacto": a["impacto"], "ajuda": a["ajuda"], "rotas": set(), "alvos": set()})
        r["rotas"].add(a["rota"])
        r["alvos"].update(a["alvos"])
    return "\n".join(f"[{r['impacto']}] {regra}: {r['ajuda']} — {len(r['rotas'])} tela(s), ex.: {sorted(r['alvos'])[:3]}"
                     for regra, r in sorted(por_regra.items(), key=lambda x: (x[1]["impacto"] not in GRAVES, x[0])))


@pytest.mark.parametrize("perfil", ["visitante", "colaborador", "admin"])
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_axe_sem_violacoes_graves(pagina, admin_api, colaborador, capturar, request, perfil, tema):
    """US5/FR-007 — nenhuma violação WCAG 2.2 AA crítica ou séria nas telas do perfil, no tema claro e no escuro."""
    if perfil == "visitante":
        ir(pagina, "#/dashboard")
        rotas = ROTAS_PUBLICAS
    else:
        entrar_por_api(pagina, (admin_api if perfil == "admin" else colaborador["api"]).tokens)
        rotas = ROTAS_ADMIN if perfil == "admin" else ROTAS_COLABORADOR
    pagina.evaluate("t => { App.state.theme = t; App.save && App.save(); App.applyTheme(); }", tema)
    achados = _varrer(pagina, rotas)
    destino = request.config._e2e["pasta"] / f"axe_{perfil}_{tema}.json"
    destino.write_text(json.dumps(achados, ensure_ascii=False, indent=1))
    graves = [a for a in achados if a["impacto"] in GRAVES]
    assert not graves, f"{len(graves)} violação(ões) grave(s) ({destino.name}):\n" + _resumo(graves)
