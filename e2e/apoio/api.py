"""Cliente mínimo da API da Intranet para preparar dados dos testes (nunca aponta para produção)."""
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request


def unico() -> str:
    return secrets.token_hex(4)


def senha_forte() -> str:
    # Sempre cumpre as regras de validate_password: maiúscula, minúscula, número e especial.
    return f"E2e#{secrets.token_hex(5)}Ab1"


def exigir_local(url: str) -> None:
    host = urllib.parse.urlparse(url).hostname
    if host not in ("localhost", "127.0.0.1"):
        raise RuntimeError(f"A suíte E2E só roda contra localhost (recebeu {host}).")


class ApiErro(Exception):
    def __init__(self, status: int, corpo: object):
        super().__init__(f"HTTP {status}: {corpo}")
        self.status, self.corpo = status, corpo


class Api:
    def __init__(self, base: str, tokens: dict | None = None):
        exigir_local(base)
        self.base = base.rstrip("/")
        self.tokens = tokens or {}

    @property
    def token(self) -> str | None:
        return self.tokens.get("access_token")

    def req(self, metodo: str, caminho: str, corpo: object = None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        cab = {"Content-Type": "application/json"}
        if self.token:
            cab["Authorization"] = f"Bearer {self.token}"
        pedido = urllib.request.Request(self.base + caminho, data=dados, method=metodo, headers=cab)
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                bruto = r.read()
                return json.loads(bruto) if bruto else None
        except urllib.error.HTTPError as e:
            bruto = e.read()
            try:
                corpo_erro = json.loads(bruto)
            except ValueError:
                corpo_erro = bruto.decode(errors="replace")[:300]
            raise ApiErro(e.code, corpo_erro) from None

    def get(self, caminho: str):
        return self.req("GET", caminho)

    def post(self, caminho: str, corpo: object = None):
        return self.req("POST", caminho, corpo)

    def put(self, caminho: str, corpo: object = None):
        return self.req("PUT", caminho, corpo)

    def delete(self, caminho: str):
        return self.req("DELETE", caminho)

    def itens(self, caminho: str) -> list:
        """Todos os itens de uma rota paginada (Page: page/page_size ≤ 100) ou de uma lista simples."""
        sep = "&" if "?" in caminho else "?"
        todos, pagina = [], 1
        while True:
            r = self.get(f"{caminho}{sep}page={pagina}&page_size=100")
            if not isinstance(r, dict) or "items" not in r:
                return r
            todos += r["items"]
            if len(todos) >= r["total"] or not r["items"]:
                return todos
            pagina += 1

    @classmethod
    def entrar(cls, base: str, email: str, senha: str) -> "Api":
        api = cls(base)
        api.tokens = api.post("/auth/login", {"email": email, "senha": senha})
        return api

    def trocar_senha(self, atual: str, nova: str) -> None:
        self.tokens = self.post("/auth/change-password", {"senha_atual": atual, "nova_senha": nova})


def setor_comum(admin: Api) -> dict:
    """Um setor que não é o de TI (quem é de TI vira atendente de chamados)."""
    setores = admin.itens("/setores")
    comuns = [s for s in setores if "TI" not in s["nome"].upper().split() and "TECNOLOGIA" not in s["nome"].upper()]
    return (comuns or setores)[0]


def criar_colaborador(admin: Api, parte: str, perfil: str = "COLABORADOR", setor: dict | None = None) -> dict:
    """Cria um usuário só desta execução, já com a senha própria definida (sem senha temporária)."""
    tag = unico()
    temporaria, definitiva = senha_forte(), senha_forte()
    setor = setor or setor_comum(admin)
    criado = admin.post("/auth/register", {
        "nome": f"E2E {parte.upper()} {tag}", "email": f"e2e-{parte}-{tag}@example.com",
        "senha": temporaria, "setor_id": setor["id"], "perfil": perfil, "cargo": "Teste automatizado",
    })
    api = Api.entrar(admin.base, criado["email"], temporaria)
    api.trocar_senha(temporaria, definitiva)
    return {"id": criado["id"], "nome": criado["nome"], "email": criado["email"], "senha": definitiva,
            "setor": setor, "api": api}
