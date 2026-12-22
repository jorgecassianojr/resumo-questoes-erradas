"""Conferência dos fragmentos da redação (Etapa 4.2 do SKILL.md e fim do prompt de redação).

    python conferir.py <DIR_TRABALHO> <DIR_SKILL> <N | --todos>

Confere `fragmentos\\grupo-N.html` contra o `plano.json` (h2 do plano, itens = plano, mínimos do peso, termos
proibidos, "Por quê", riscado → correto, chips do tipo do `config.json`, matador sem "?") e, em cima disso:
o `data-q` de toda questão do grupo, nenhum `data-q` de fora dele, nenhum `span.neg` escrito à mão e,
nos blocos melhorados (os que têm `anterior\\{id}.html`), a lista do que saiu (`anterior\\saiu-{id}.md`).

Imprime `FALHA: …` e `AVISO: …` e fecha com `N falha(s), M aviso(s)`. Com `--todos`, confere cada
`fragmentos\\grupo-*.html` em ordem numérica (`grupo N:` antes das linhas), acusa o grupo do plano sem fragmento
(`FALHA: grupo N: fragmento ausente`) e fecha com `TOTAL: …`.
Saída 1 se houver falha ou erro de uso/dados (`ERRO: …`).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def conferir_grupo(trab: Path, dir_skill: Path, grupo: int) -> tuple[list[str], list[str]]:
    """Falhas e avisos (sem os prefixos) do fragmento do grupo."""
    sys.path.insert(0, str(dir_skill / "scripts"))
    from checagens import checar
    plano = json.loads((trab / "plano.json").read_text(encoding="utf-8"))
    tipo = json.loads((trab / "config.json").read_text(encoding="utf-8"))["tipo"]  # os chips do cartão seguem o tipo
    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            tema["assuntos"] = [a for a in tema["assuntos"] if a["grupo"] == grupo]
    fragmento = (trab / "fragmentos" / f"grupo-{grupo}.html").read_text(encoding="utf-8")
    relatorio = checar('<main class="conteudo">' + fragmento + "</main>", plano, tipo)
    falhas = [f for f in relatorio.falhas if "data-q=" not in f]  # no fragmento o data-q é obrigatório
    citadas = {q for valor in re.findall(r'data-q="([^"]*)"', fragmento) for q in valor.split()}
    previstas = {q for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"] for q in a["questoes"]}
    falhas += [f"{q}: questão do grupo sem data-q" for q in sorted(previstas - citadas)]
    falhas += [f"{q}: data-q de questão de fora do grupo" for q in sorted(citadas - previstas)]
    falhas += ["span.neg escrito à mão (a montagem marca a negação)"] if 'class="neg"' in fragmento else []
    falhas += [f"{a['id']}: bloco melhorado sem anterior\\saiu-{a['id']}.md (o que saiu do bloco e por quê)"
               for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]
               if (trab / "anterior" / f"{a['id']}.html").is_file() and not (trab / "anterior" / f"saiu-{a['id']}.md").is_file()]
    return falhas, list(relatorio.avisos)


def _linhas(falhas: list[str], avisos: list[str]) -> list[str]:
    return [f"FALHA: {f}" for f in falhas] + [f"AVISO: {a}" for a in avisos]


def _grupos_dos_fragmentos(trab: Path) -> list[int]:
    numeros = [int(m[1]) for f in (trab / "fragmentos").glob("grupo-*.html") if (m := re.fullmatch(r"grupo-(\d+)\.html", f.name))]
    return sorted(numeros)


def _grupos_do_plano(trab: Path) -> set[int]:
    plano = json.loads((trab / "plano.json").read_text(encoding="utf-8"))
    # grupo 0: assunto intacto, que vem da base do banco e não tem fragmento de redator
    return {a["grupo"] for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]} - {0}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3 or (args[2] != "--todos" and not args[2].isdigit()):
        print("uso: python conferir.py <DIR_TRABALHO> <DIR_SKILL> <N | --todos>")
        return 1
    trab, dir_skill = Path(args[0]), Path(args[1])
    try:
        if not (trab / "plano.json").is_file():
            raise FileNotFoundError(f"não há plano.json em {trab}")
        grupos = _grupos_dos_fragmentos(trab) if args[2] == "--todos" else [int(args[2])]
        if not grupos:
            raise FileNotFoundError(f"não há fragmentos\\grupo-*.html em {trab}")
        if args[2] == "--todos":
            grupos = sorted(set(grupos) | _grupos_do_plano(trab))
        total_falhas = total_avisos = 0
        for grupo in grupos:
            if args[2] == "--todos" and not (trab / "fragmentos" / f"grupo-{grupo}.html").is_file():
                print(f"FALHA: grupo {grupo}: fragmento ausente")
                total_falhas += 1
                continue
            if args[2] == "--todos":
                print(f"grupo {grupo}:")
            falhas, avisos = conferir_grupo(trab, dir_skill, grupo)
            for linha in _linhas(falhas, avisos):
                print(linha)
            if args[2] != "--todos":
                print(f"{len(falhas)} falha(s), {len(avisos)} aviso(s)")
            total_falhas, total_avisos = total_falhas + len(falhas), total_avisos + len(avisos)
    except (OSError, ValueError, KeyError) as erro:
        print(f"ERRO: {erro}")
        return 1
    if args[2] == "--todos":
        print(f"TOTAL: {total_falhas} falha(s), {total_avisos} aviso(s)")
    return 1 if total_falhas else 0


if __name__ == "__main__":
    sys.exit(main())
