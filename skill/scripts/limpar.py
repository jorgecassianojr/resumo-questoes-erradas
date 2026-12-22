"""Limpeza depois da entrega de um resumo (Etapa 7.3 do SKILL.md).

    python limpar.py <DIR_TRABALHO> <arquivo final publicado>

Apaga só o que a própria skill criou em `%TEMP%\\resumo-questoes-erradas`:
- os diretórios de trabalho das execuções anteriores, inteiros, e as pastas do estudante; fica a atualização do
  banco que ainda não foi publicada (`MANTIDA: …`), com a pasta do estudante dela;
- no diretório desta execução, o que não serve mais: telas e PDF de verificação, prompts gerados, lotes e
  imagens de entrada, cópias cruas das fontes e arquivos soltos (scripts de apoio).

Fica, no diretório desta execução, o que permite ajustar o resumo e montá-lo de novo: `questoes.json`,
`config.json`, `plano.json`, `plano.md`, `divergencias.json`, `resumo.html`, `fragmentos`, `diagnostico`,
`revisao` e os dossiês (`dossies\\*.md`). A execução seguinte o apaga.

Nada fora dessa pasta é tocado: o export, o resumo entregue, as pastas consultadas e o projeto ficam como estão.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

PASTA_DA_SKILL = "resumo-questoes-erradas"
ARQUIVOS_QUE_FICAM = {"questoes.json", "config.json", "plano.json", "plano.md", "divergencias.json", "resumo.html"}
PASTAS_QUE_FICAM = {"fragmentos", "diagnostico", "revisao", "dossies"}


class Recusa(Exception):
    """A limpeza não pode rodar; a mensagem vai na linha `ERRO: …`."""


def _tamanho(caminho: Path) -> int:
    if caminho.is_file():
        return caminho.stat().st_size
    return sum(f.stat().st_size for f in caminho.rglob("*") if f.is_file())


def _apagar(caminho: Path) -> int:
    """Apaga o arquivo ou a pasta e devolve os bytes liberados."""
    bytes_ = _tamanho(caminho)
    if caminho.is_dir():
        shutil.rmtree(caminho)
    else:
        caminho.unlink()
    return bytes_


def nao_publicadas(raiz: Path) -> list[Path]:
    """Os diretórios de trabalho com uma atualização do banco aberta e ainda não publicada."""
    return sorted(a.parent for a in raiz.glob("*/atualizacao.json")
                  if not json.loads(a.read_text(encoding="utf-8"))["publicada"])


def _comecando(pasta: Path) -> bool:
    """Execução de outra conversa que ainda não abriu a atualização: sem `atualizacao.json` e criada há menos de um dia."""
    return (not pasta.name.startswith("estudante-") and not (pasta / "atualizacao.json").is_file()
            and time.time() - pasta.stat().st_mtime < 86_400)


def alvos(trabalho: Path) -> list[Path]:
    """O que a limpeza apaga, sem apagar nada: execuções anteriores e o que sobra nesta."""
    abertas = nao_publicadas(trabalho.parent)
    em_uso = {f.read_text(encoding="utf-8").strip() for p in abertas for f in (p / "aluno").rglob("pasta.txt")}
    anteriores = [p for p in trabalho.parent.iterdir()
                  if p.is_dir() and p != trabalho and p not in abertas and str(p) not in em_uso and not _comecando(p)]
    desta = [p for p in trabalho.iterdir()
             if p.name not in (PASTAS_QUE_FICAM if p.is_dir() else ARQUIVOS_QUE_FICAM)]
    dossies = trabalho / "dossies"
    fontes = [p for p in dossies.iterdir() if p.is_dir() or p.suffix != ".md"] if dossies.is_dir() else []
    return sorted(anteriores) + sorted(desta) + sorted(fontes)


def conferir(trabalho: Path, entregue: Path) -> None:
    if trabalho.parent.name != PASTA_DA_SKILL or not (trabalho / "questoes.json").is_file():
        raise Recusa(f"{trabalho} não é um diretório de trabalho da skill ({PASTA_DA_SKILL}\\…, com questoes.json)")
    if trabalho in nao_publicadas(trabalho.parent):
        raise Recusa("esta atualização ainda não foi publicada (banco.py publicar)")
    if not entregue.is_file() or entregue.stat().st_size == 0:
        raise Recusa(f"o resumo entregue não existe: {entregue} (a limpeza só roda depois da entrega)")
    if trabalho in entregue.resolve().parents:
        raise Recusa("o resumo entregue está dentro do diretório de trabalho; publique-o antes (banco.py publicar)")


def limpar(trabalho: Path, entregue: Path) -> tuple[int, int]:
    """Apaga os alvos e devolve (quantos, bytes liberados)."""
    trabalho, entregue = trabalho.resolve(), entregue.resolve()
    conferir(trabalho, entregue)
    lista = alvos(trabalho)
    return len(lista), sum(_apagar(p) for p in lista)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("uso: python limpar.py <DIR_TRABALHO> <arquivo final entregue>")
        return 1
    try:
        quantos, bytes_ = limpar(Path(args[0]), Path(args[1]))
    except Recusa as erro:
        print(f"ERRO: {erro}")
        return 1
    for pasta in nao_publicadas(Path(args[0]).resolve().parent):
        print(f"MANTIDA: {pasta} (atualização não publicada)")
    print(f"limpeza: {quantos} item(ns) apagado(s), {bytes_ / 1_048_576:.1f} MB liberados; "
          f"fica só o que remonta este resumo em {Path(args[0]).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
