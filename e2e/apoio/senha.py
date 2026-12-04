"""Casos de senha e o veredito do servidor (validate_password), para comparar com o front (FR-007)."""
import json
import subprocess
from pathlib import Path

CASOS = [
    "abc", "abcdefgh", "ABCDEFGH", "12345678", "Abcdefgh", "Abcdefg1", "abcdefg1!", "ABCDEFG1!", "Abcdefgh!",
    "Abcde1!", "Abcdef1!", "Senha 123", "Sénha123", "ÁÉÍÓÚáéí1", "Abc!1234567890", "Aa1!" + "é" * 34, "Aa1!" + "é" * 35,
]


def veredito_backend(backend: Path, casos: list[str] = CASOS) -> dict[str, bool]:
    """True = o servidor aceita. Roda a função real do backend com o Python do .venv dele."""
    codigo = (
        "import json,sys\n"
        "from app.core.security import validate_password\n"
        "r={}\n"
        "for s in json.loads(sys.stdin.read()):\n"
        "    try: validate_password(s); r[s]=True\n"
        "    except ValueError: r[s]=False\n"
        "print(json.dumps(r))\n"
    )
    saida = subprocess.run([str(backend / ".venv/bin/python"), "-c", codigo], input=json.dumps(casos),
                           capture_output=True, text=True, cwd=backend, check=True)
    return json.loads(saida.stdout)
