"""Ações de tela reaproveitadas pelas partes: navegar, entrar, sair, ler o aviso (toast)."""
import json
import re

SESSION_KEY = "decos_intranet_session"  # src/services/api.js

ROTAS_PUBLICAS = ["#/dashboard", "#/avisos", "#/eventos", "#/documentos", "#/faq"]
ROTAS_COLABORADOR = ["#/dashboard", "#/avisos", "#/aniversariantes", "#/aniversariantes/hoje", "#/revisoes", "#/eventos",
                     "#/documentos", "#/faq", "#/diretorio", "#/perfil", "#/configuracoes", "#/agenda", "#/painel",
                     "#/vagas", "#/notificacoes", "#/trocar-senha"]
ROTAS_GESTAO = ["#/admin/vagas", "#/admin/noticias", "#/admin/noticias/nova", "#/admin/documentos", "#/admin/documentos/novo",
                "#/admin/usuarios", "#/admin/importacao", "#/admin/validades", "#/admin/indicadores", "#/admin/acessos",
                "#/admin/funcionalidades", "#/admin/chamados", "#/admin/eventos", "#/admin/eventos/novo", "#/admin/calendario",
                "#/admin/revisao", "#/admin/treinamentos", "#/admin/faqs", "#/admin/auditoria"]
ROTAS_ADMIN = ROTAS_COLABORADOR + ROTAS_GESTAO

TEXTO_QUEBRADO = re.compile(r"\bundefined\b|\bNaN\b|\[object Object\]|\bnull\b(?! *[-–])")


def esperar_pronto(pg) -> None:
    pg.wait_for_function("() => window.App && App.state && App.state.ready && !document.querySelector('#app > [role=status]')",
                         timeout=20000)
    pg.wait_for_load_state("networkidle")


def ir(pg, rota: str) -> None:
    """Abre a rota; se já estiver na SPA, só troca o hash (como um clique faria)."""
    if pg.url.startswith(pg.base_front):
        pg.evaluate("r => { location.hash = r }", rota)
    else:
        pg.goto(f"{pg.base_front}{rota}")
    esperar_pronto(pg)
    pg.wait_for_timeout(250)  # o render roda no hashchange; deixa o próximo quadro terminar


def hash_atual(pg) -> str:
    return pg.evaluate("location.hash")


def abrir_login(pg) -> None:
    # `#/login` aberto direto numa aba nova cai no Início (store.js); o caminho real é pelo "Entrar".
    ir(pg, "#/dashboard")
    ir(pg, "#/login")
    pg.wait_for_selector('[data-action="do-login"] input[name=email]')


def entrar(pg, email: str, senha: str, esperar_sair_do_login: bool = True) -> None:
    abrir_login(pg)
    form = pg.locator('[data-action="do-login"]')
    form.locator("input[name=email]").fill(email)
    form.locator("input[name=senha]").fill(senha)
    form.locator("button[type=submit]").click()
    if esperar_sair_do_login:
        pg.wait_for_function("() => location.hash !== '#/login'", timeout=15000)
        esperar_pronto(pg)


def entrar_por_api(pg, tokens: dict, rota: str = "#/dashboard") -> None:
    """Sessão pronta sem passar pela tela de login (para partes que não testam o login)."""
    # Validade real do access token: com 0 o front renovaria na hora e queimaria o refresh desta sessão.
    sessao = {"accessToken": tokens["access_token"], "refreshToken": tokens["refresh_token"]}
    if not pg.url.startswith(pg.base_front):
        pg.goto(f"{pg.base_front}#/dashboard")
    pg.evaluate("([k, v, s]) => localStorage.setItem(k, JSON.stringify({...JSON.parse(v), accessExpiresAt: Date.now() + s * 1000}))",
                [SESSION_KEY, json.dumps(sessao), int(tokens.get("expires_in", 3600))])
    pg.reload()
    esperar_pronto(pg)
    if rota != hash_atual(pg):
        ir(pg, rota)


def sair(pg) -> None:
    # No celular o botão fica no menu lateral fechado; o clique programático usa o mesmo handler.
    pg.evaluate("document.querySelector('[data-action=logout]').click()")
    pg.wait_for_function("() => !App.state.auth", timeout=10000)


def toast(pg, timeout: int = 5000) -> str:
    pg.wait_for_selector("#toast", state="visible", timeout=timeout)
    return (pg.text_content("#toast") or "").strip()


def esperar_toast_sumir(pg) -> None:
    try:
        pg.wait_for_selector("#toast", state="hidden", timeout=8000)
    except Exception:
        pass


def linha_usuario(pg, email: str):
    """Linha do usuário em Administração > Usuários (a lista é paginada: busca pelo e-mail)."""
    ir(pg, "#/admin/usuarios")
    pg.select_option("#us-status", "")  # o padrão mostra só os ativos
    pg.fill("#us-busca", email)
    linha = pg.locator("tr.user-row", has_text=email)
    linha.wait_for(state="visible")
    return linha


def painel(pg):
    pg.wait_for_selector("#side-panel.open .panel-content")
    return pg.locator("#side-panel .panel-content")


def texto_quebrado(pg) -> list[str]:
    corpo = pg.inner_text("#app")
    return sorted(set(TEXTO_QUEBRADO.findall(corpo)))


def rolagem_horizontal(pg) -> int:
    return pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def culpados_rolagem(pg) -> list[str]:
    """Elementos que passam da largura da janela sem estar dentro de uma área com rolagem própria."""
    return pg.evaluate("""() => { const W = innerWidth, out = [];
      for (const e of document.querySelectorAll('#app *')) { const r = e.getBoundingClientRect();
        if (r.right <= W + 1 || !r.width) continue;
        let p = e.parentElement, contido = false;
        for (; p; p = p.parentElement) { const s = getComputedStyle(p);
          if (/(auto|scroll|hidden|clip)/.test(s.overflowX) && p.getBoundingClientRect().right <= W + 1) { contido = true; break; } }
        if (!contido) out.push(`${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}.${[...e.classList].slice(0, 3).join('.')}`); }
      return out; }""")


def so_paginacao(culpados: list[str]) -> bool:
    """A barra de paginação numerada (wireList) é o defeito conhecido D-005."""
    return bool(culpados) and all(c.startswith("button.pg") or "pager" in c or c.startswith("div.flex.gap-1.5") for c in culpados)


def nome_arquivo(rota: str) -> str:
    return re.sub(r"[^\w-]+", "_", rota.strip("#/")) or "raiz"
