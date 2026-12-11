"""Base da suíte E2E (specs/005): configuração, navegador, observador de erros, nova tentativa e relatório."""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import pytest
from _pytest.runner import runtestprotocol
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from apoio.api import Api, criar_colaborador, exigir_local  # noqa: E402

FRONT = os.environ.get("E2E_FRONT_URL", "http://localhost:5500/index.html")
API = os.environ.get("E2E_API_URL", "http://localhost:8000")
BACKEND = Path(os.environ.get("INTRANET_BACKEND", AQUI.parent.parent / "Intranet_backend")).resolve()
TAMANHOS = {"desktop": {"width": 1366, "height": 860}, "celular": {"width": 412, "height": 860}}
PARTES = {1: "Visitante e guarda de rotas", 2: "Autenticação e senha forte", 3: "Navegação e permissões por perfil",
          4: "Conteúdo institucional", 5: "Área pessoal", 6: "Chamados", 7: "Administração", 8: "Qualidade transversal",
          9: "Acessibilidade (axe-core)", 10: "Rede ruim e falhas", 11: "Exploratório", 12: "Visual"}

# Console do navegador: o que não é defeito do produto.
CONSOLE_PERMITIDO = [
    re.compile(r"favicon"),
    # Resposta 4xx esperada (senha errada, rota sem permissão): o próprio teste confere a mensagem.
    re.compile(r"Failed to load resource: the server responded with a status of 4\d\d"),
]


def _env_backend() -> dict:
    arq = BACKEND / ".env"
    if not arq.exists():
        return {}
    return {k.strip(): v.strip() for k, v in (l.split("=", 1) for l in arq.read_text().splitlines()
                                              if "=" in l and not l.lstrip().startswith("#"))}


ENV = _env_backend()
_CONFIG = None


def pytest_addoption(parser):
    parser.addoption("--sem-nova-tentativa", action="store_true", help="não refaz o teste que falhou")
    parser.addoption("--navegador", default="chromium", choices=["chromium", "firefox", "webkit"],
                     help="motor do navegador: chromium (Chrome/Edge), firefox ou webkit (Safari)")


def pytest_configure(config):
    exigir_local(FRONT)
    exigir_local(API)
    motor = config.getoption("--navegador", "chromium")
    pasta = AQUI / "relatorios" / (datetime.now().strftime("%Y-%m-%d_%H%M%S") + ("" if motor == "chromium" else f"_{motor}"))
    (pasta / "capturas").mkdir(parents=True, exist_ok=True)
    config._e2e = {"pasta": pasta, "resultados": {}, "inicio": time.time()}
    global _CONFIG
    _CONFIG = config


def pytest_sessionstart(session):
    for nome, url in (("API", f"{API}/health"), ("front", FRONT)):
        try:
            urllib.request.urlopen(url, timeout=5)
        except Exception as e:  # noqa: BLE001
            pytest.exit(f"{nome} fora do ar ({url}): {e}. Rode ./ambiente.sh up", returncode=3)
    if not ENV.get("SEED_ADMIN_EMAIL") or not ENV.get("SEED_ADMIN_PASSWORD"):
        pytest.exit(f"SEED_ADMIN_EMAIL/SEED_ADMIN_PASSWORD ausentes em {BACKEND / '.env'}", returncode=3)
    # Configuração global do banco de teste: com um módulo desligado, dezenas de testes falhariam em cascata.
    admin = Api.entrar(API, ENV["SEED_ADMIN_EMAIL"], ENV["SEED_ADMIN_PASSWORD"])
    desligados = [f["codigo"] for f in admin.get("/funcionalidades") if "ADMIN" not in f["ligada_para"]]
    if desligados:
        pytest.exit(f"Módulos desligados no banco de teste: {desligados}. Religue em Administração > Funcionalidades "
                    "ou recrie o banco (./ambiente.sh down --apagar && ./ambiente.sh up).", returncode=3)
    # Preferências da conta ADMIN (texto 200%, tela inicial...) mudam todas as capturas e medidas dos testes.
    # O tema fica de fora: os testes sempre escolhem o tema que usam.
    mudadas = {k: v for k, v in admin.get("/auth/me")["preferencias"].items() if k != "tema" and v not in (None, [], {})}
    if mudadas:
        pytest.exit(f"A conta ADMIN de teste está com preferências alteradas: {mudadas}. Volte ao padrão em Configurações "
                    "ou recrie o banco.", returncode=3)


# ---------------------------------------------------------------- fixtures

@pytest.fixture(scope="session")
def cfg():
    return {"front": FRONT, "api": API, "backend": BACKEND,
            "admin": (ENV["SEED_ADMIN_EMAIL"], ENV["SEED_ADMIN_PASSWORD"])}


@pytest.fixture(scope="session")
def navegador(pytestconfig):
    motor = pytestconfig.getoption("--navegador")
    if motor == "webkit":
        # As bibliotecas do WebKit ficam em minibrowser-*/sys/lib (ver webkit-deps.sh), fora do lugar que o
        # Playwright confere; sem sudo no WSL, a conferência é desligada e o plugin de vídeo é apontado aqui.
        sys_lib = next(Path.home().glob(".cache/ms-playwright/webkit-*/minibrowser-wpe/sys/lib"), None)
        os.environ.setdefault("PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS", "1")
        if sys_lib:
            os.environ.setdefault("GST_PLUGIN_PATH", str(sys_lib / "gstreamer-1.0"))
            os.environ.setdefault("GIO_EXTRA_MODULES", str(sys_lib / "gio/modules"))  # HTTPS (glib-networking)
    with sync_playwright() as p:
        b = getattr(p, motor).launch(headless=not os.environ.get("E2E_HEADED"), slow_mo=int(os.environ.get("E2E_SLOWMO", "0")))
        # No WebKit o "celular" é um iPhone de verdade (toque, tela e user agent do Safari móvel).
        b.iphone = {k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"} if motor == "webkit" else None
        yield b
        b.close()


@pytest.fixture(scope="session")
def admin_api(cfg) -> Api:
    return Api.entrar(API, *cfg["admin"])


@pytest.fixture(scope="module")
def colaborador(admin_api, request) -> dict:
    """Colaborador comum criado só para este arquivo de parte."""
    parte = re.search(r"test_(p\d)", request.module.__name__).group(1)
    return criar_colaborador(admin_api, parte)


@pytest.fixture
def abrir(navegador, request):
    """Fábrica de páginas: abrir("desktop") / abrir("celular"). Cada página tem contexto próprio
    (sessão separada) e um observador de erros que reprova o teste no fim."""
    paginas = []

    def _abrir(tamanho: str = "desktop", tema: str = "light"):
        aparelho = navegador.iphone if tamanho == "celular" and navegador.iphone else {"viewport": TAMANHOS[tamanho]}
        ctx = navegador.new_context(**aparelho, locale="pt-BR", timezone_id="America/Sao_Paulo", color_scheme=tema)
        ctx.set_default_timeout(10000)
        pg = ctx.new_page()
        pg.base_front = FRONT
        pg.tamanho = tamanho
        pg.problemas = []
        pg.on("pageerror", lambda e: pg.problemas.append(f"erro de JS: {e}"))

        def _console(m):
            if m.type == "error" and not any(p.search(m.text) for p in CONSOLE_PERMITIDO):
                pg.problemas.append(f"console: {m.text[:240]}")
        pg.on("console", _console)
        pg.on("response", lambda r: r.url.startswith(API) and r.status >= 500
              and pg.problemas.append(f"HTTP {r.status} {r.request.method} {r.url[len(API):]}"))
        paginas.append(pg)
        return pg

    request.node._paginas = paginas
    yield _abrir
    problemas = []
    for pg in paginas:
        problemas += [f"[{pg.tamanho}] {p}" for p in pg.problemas]
    if problemas:
        _capturar(request.node, "erros")
    for pg in paginas:
        pg.context.close()
    if problemas:
        pytest.fail("Erros na página durante o teste:\n  " + "\n  ".join(dict.fromkeys(problemas)), pytrace=False)


@pytest.fixture
def pagina(abrir):
    return abrir("desktop")


@pytest.fixture
def capturar(request):
    """capturar(pg, "nome") grava a tela inteira em capturas/ e anexa ao relatório."""
    def _cap(pg, nome: str):
        pasta = request.config._e2e["pasta"] / "capturas"
        arq = pasta / f"{_slug(request.node.nodeid)}__{nome}.png"
        pg.screenshot(path=str(arq), full_page=True, scale="css")  # iPhone (3x) passaria do limite de 32 767 px
        request.node.__dict__.setdefault("_capturas", []).append(arq.name)
        return arq
    return _cap


# ---------------------------------------------------------------- nova tentativa + relatório

def _slug(texto: str) -> str:
    return re.sub(r"[^\w.-]+", "_", texto.split("::", 1)[-1])[:120]


def _capturar(item, sufixo: str):
    pasta = item.config._e2e["pasta"] / "capturas"
    for i, pg in enumerate(getattr(item, "_paginas", [])):
        try:
            arq = pasta / f"{_slug(item.nodeid)}__{sufixo}{i or ''}.png"
            pg.screenshot(path=str(arq), full_page=True, scale="css")  # iPhone (3x) passaria do limite de 32 767 px
            item.__dict__.setdefault("_capturas", []).append(arq.name)
        except Exception:  # noqa: BLE001 - página já fechada
            pass


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    resultado = yield
    rep = resultado.get_result()
    if rep.when == "call" and rep.failed:
        _capturar(item, "falha")


def pytest_runtest_protocol(item, nextitem):
    item.ihook.pytest_runtest_logstart(nodeid=item.nodeid, location=item.location)
    item._capturas = []
    reports = runtestprotocol(item, nextitem=nextitem, log=False)
    primeira = next((r for r in reports if r.failed), None)
    if primeira and not item.config.getoption("--sem-nova-tentativa"):
        reports = runtestprotocol(item, nextitem=nextitem, log=False)
    for r in reports:
        r.e2e_instavel = bool(primeira) and not any(x.failed for x in reports)
        r.e2e_primeira = primeira.longreprtext[-1500:] if primeira else ""
        r.e2e_capturas = list(dict.fromkeys(getattr(item, "_capturas", [])))
        r.e2e_parte = next((int(m.name[5:]) for m in item.iter_markers() if re.fullmatch(r"parte\d+", m.name)), 0)
        r.e2e_doc = (item.obj.__doc__ or "").strip().splitlines()[0] if getattr(item, "obj", None) and item.obj.__doc__ else ""
        item.ihook.pytest_runtest_logreport(report=r)
    item.ihook.pytest_runtest_logfinish(nodeid=item.nodeid, location=item.location)
    return True


def pytest_runtest_logreport(report):
    if _CONFIG is None:
        return
    res = _CONFIG._e2e["resultados"]
    atual = res.setdefault(report.nodeid, {
        "id": report.nodeid.split("::", 1)[-1], "arquivo": report.nodeid.split("::")[0],
        "parte": getattr(report, "e2e_parte", 0), "historia": getattr(report, "e2e_doc", ""),
        "veredito": "passou", "duracao_s": 0.0, "detalhe": "", "capturas": []})
    atual["duracao_s"] = round(atual["duracao_s"] + report.duration, 2)
    atual["capturas"] = getattr(report, "e2e_capturas", atual["capturas"])
    if hasattr(report, "wasxfail") and report.skipped:
        atual["veredito"] = "defeito"
        atual["detalhe"] = f"Defeito conhecido, confirmado nesta execução — {report.wasxfail}"
    elif report.skipped and atual["veredito"] == "passou":
        atual["veredito"] = "pulado"
        atual["detalhe"] = str(report.longrepr[-1]) if isinstance(report.longrepr, tuple) else ""
    elif report.failed and atual["veredito"] != "defeito":
        atual["veredito"] = "falhou"
        atual["detalhe"] = report.longreprtext[-1500:]
    elif getattr(report, "e2e_instavel", False) and atual["veredito"] == "passou":
        atual["veredito"] = "instavel"
        atual["detalhe"] = "Falhou na 1ª tentativa e passou na 2ª:\n" + report.e2e_primeira


def pytest_sessionfinish(session, exitstatus):
    cfg = session.config
    if not hasattr(cfg, "_e2e"):
        return
    pasta, res = cfg._e2e["pasta"], list(cfg._e2e["resultados"].values())
    if not res:
        return
    (pasta / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    icone = {"passou": "✅", "falhou": "❌", "instavel": "⚠️", "defeito": "🐞", "pulado": "⏭️"}
    linhas = [f"# Relatório E2E — {pasta.name}", "",
              f"Front `{FRONT}` · API `{API}` · duração {time.time() - cfg._e2e['inicio']:.0f}s", "",
              "| Parte | Passou | Falhou | Instável | Defeito conhecido | Pulado |", "|---|---|---|---|---|---|"]
    for n in sorted({r["parte"] for r in res}):
        da = [r for r in res if r["parte"] == n]
        cont = {v: sum(r["veredito"] == v for r in da) for v in icone}
        linhas.append(f"| [{n}. {PARTES.get(n, 'Sem parte')}](parte{n}.md) | {cont['passou']} | {cont['falhou']} | "
                      f"{cont['instavel']} | {cont['defeito']} | {cont['pulado']} |")
        doc = [f"# Parte {n} — {PARTES.get(n, '')}", "", "| | Cenário | Cobre | Tempo |", "|---|---|---|---|"]
        doc += [f"| {icone[r['veredito']]} | `{r['id']}` | {r['historia']} | {r['duracao_s']}s |" for r in da]
        for r in da:
            if r["veredito"] in ("falhou", "instavel", "defeito", "pulado") or r["capturas"]:
                doc += ["", f"## {icone[r['veredito']]} `{r['id']}`", ""]
                if r["detalhe"]:
                    doc += ["```text", r["detalhe"].strip(), "```"]
                doc += [f"![{c}](capturas/{c})" for c in r["capturas"][:12]]
        (pasta / f"parte{n}.md").write_text("\n".join(doc) + "\n")
    falhas = [r for r in res if r["veredito"] in ("falhou", "instavel", "defeito")]
    if falhas:
        linhas += ["", "## Falhas, instabilidades e defeitos conhecidos (ver specs/005-e2e-playwright-suite/defeitos.md)", ""]
        linhas += [f"- {icone[r['veredito']]} parte {r['parte']}: `{r['id']}`" for r in falhas]
    (pasta / "resumo.md").write_text("\n".join(linhas) + "\n")
    print(f"\nRelatório: {pasta / 'resumo.md'}")
