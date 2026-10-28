"""Descobre o modelo e o esforço da conversa pelo registro do Claude Code.

Uso: python modelo_esforco.py [pasta_projetos]   (padrão: %USERPROFILE%\\.claude\\projects)
Imprime "modelo esforço" (ex.: "claude-opus-5-5 xhigh"), com "?" no que não achar.

Lê o `.jsonl` mais recente em `<pasta_projetos>\\*\\` (as conversas; os subagentes ficam
um nível abaixo e não contam). O modelo é o do último registro `assistant` cujo modelo não
começa por "<" (como "<synthetic>"); o esforço é o do último `perTurnEffort`.
"""
import json
import sys
from pathlib import Path


def _mais_recente(pasta_projetos: Path) -> Path | None:
    arquivos = list(Path(pasta_projetos).glob("*/*.jsonl"))
    return max(arquivos, key=lambda f: f.stat().st_mtime) if arquivos else None


def _ler(linha: str) -> dict:
    """O registro da linha; {} para linha cortada (o arquivo está sendo escrito) ou que não é objeto."""
    try:
        registro = json.loads(linha)
    except json.JSONDecodeError:
        return {}
    return registro if isinstance(registro, dict) else {}


def descobrir(pasta_projetos: Path) -> tuple[str | None, str | None]:
    """(modelo, esforço) da conversa mais recente; None no que não houver."""
    arquivo = _mais_recente(pasta_projetos)
    modelo = esforco = None
    if arquivo is None:
        return modelo, esforco
    with arquivo.open(encoding="utf-8", errors="replace") as linhas:
        for linha in linhas:
            registro = _ler(linha)
            if registro.get("perTurnEffort"):
                esforco = registro["perTurnEffort"]
            mensagem = registro.get("message")
            if registro.get("type") == "assistant" and isinstance(mensagem, dict):
                nome = mensagem.get("model")
                if isinstance(nome, str) and nome and not nome.startswith("<"):
                    modelo = nome
    return modelo, esforco


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    pasta = Path(argv[0]) if argv else Path.home() / ".claude" / "projects"
    modelo, esforco = descobrir(pasta)
    print(f"{modelo or '?'} {esforco or '?'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
