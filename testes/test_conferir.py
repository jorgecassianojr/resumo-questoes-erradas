"""conferir.py: a conferência dos fragmentos da redação (Etapa 4.2), antes um heredoc do prompt."""
import json

from conferir import conferir_grupo, main
from test_montar import trabalho_exemplo  # noqa: F401  (fixture reaproveitada)


def _tipo_duvidas(trabalho):
    config = json.loads((trabalho / "config.json").read_text(encoding="utf-8"))
    (trabalho / "config.json").write_text(json.dumps({**config, "tipo": "duvidas"}), encoding="utf-8")


def _trocar_no_fragmento(trabalho, antigo, novo):
    arquivo = trabalho / "fragmentos" / "grupo-1.html"
    texto = arquivo.read_text(encoding="utf-8")
    assert texto.count(antigo) >= 1, antigo
    arquivo.write_text(texto.replace(antigo, novo, 1), encoding="utf-8")


def test_grupo_do_exemplo_sem_falha(trabalho_exemplo, dir_skill):
    falhas, avisos = conferir_grupo(trabalho_exemplo, dir_skill, 1)
    assert falhas == [] and avisos == []


def test_chips_seguem_o_tipo_do_config(trabalho_exemplo, dir_skill):
    _tipo_duvidas(trabalho_exemplo)
    falhas, _ = conferir_grupo(trabalho_exemplo, dir_skill, 1)
    for assunto in ("a2-1", "a2-2"):
        assert any(f.startswith(f"{assunto}: chip erro no cartão") for f in falhas), assunto


def test_data_q_faltando_e_de_fora_do_grupo(trabalho_exemplo, dir_skill):
    _trocar_no_fragmento(trabalho_exemplo, 'data-q="E13"', 'data-q="E99"')
    falhas, _ = conferir_grupo(trabalho_exemplo, dir_skill, 1)
    assert "E13: questão do grupo sem data-q" in falhas and "E99: data-q de questão de fora do grupo" in falhas


def test_span_neg_escrito_a_mao(trabalho_exemplo, dir_skill):
    _trocar_no_fragmento(trabalho_exemplo, "<p>", '<p><span class="neg">não</span> ')
    falhas, _ = conferir_grupo(trabalho_exemplo, dir_skill, 1)
    assert "span.neg escrito à mão (a montagem marca a negação)" in falhas


def test_cli_imprime_as_linhas_e_o_total(trabalho_exemplo, dir_skill, capsys):
    assert main([str(trabalho_exemplo), str(dir_skill), "1"]) == 0
    assert capsys.readouterr().out.strip().endswith("0 falha(s), 0 aviso(s)")


def test_cli_imprime_falha_e_sai_1(trabalho_exemplo, dir_skill, capsys):
    _tipo_duvidas(trabalho_exemplo)
    assert main([str(trabalho_exemplo), str(dir_skill), "1"]) == 1
    assert "FALHA: a2-1: chip erro no cartão" in capsys.readouterr().out


def test_cli_todos_soma_os_grupos_e_sai_1_com_falha(trabalho_exemplo, dir_skill, capsys):
    _tipo_duvidas(trabalho_exemplo)
    assert main([str(trabalho_exemplo), str(dir_skill), "--todos"]) == 1
    saida = capsys.readouterr().out
    assert "grupo 1:" in saida and saida.strip().splitlines()[-1].startswith("TOTAL: 4 falha(s)")


def test_cli_todos_confere_os_grupos_em_ordem_numerica(trabalho_exemplo, dir_skill, capsys):
    fragmentos = trabalho_exemplo / "fragmentos"
    for n in (2, 10):
        (fragmentos / f"grupo-{n}.html").write_text("", encoding="utf-8")
    main([str(trabalho_exemplo), str(dir_skill), "--todos"])
    ordem = [l for l in capsys.readouterr().out.splitlines() if l.startswith("grupo ")]
    assert ordem == ["grupo 1:", "grupo 2:", "grupo 10:"]


def test_cli_todos_acusa_grupo_do_plano_sem_fragmento(trabalho_exemplo, dir_skill, capsys):
    plano = json.loads((trabalho_exemplo / "plano.json").read_text(encoding="utf-8"))
    assuntos = plano["disciplinas"][0]["temas"][0]["assuntos"]
    assuntos.append({**assuntos[1], "id": "a2-3", "num": "2.3", "questoes": [], "grupo": 3})
    (trabalho_exemplo / "plano.json").write_text(json.dumps(plano), encoding="utf-8")
    assert main([str(trabalho_exemplo), str(dir_skill), "--todos"]) == 1
    linhas = capsys.readouterr().out.strip().splitlines()
    assert "FALHA: grupo 3: fragmento ausente" in linhas
    assert linhas[-1] == "TOTAL: 1 falha(s), 0 aviso(s)"


def test_cli_sem_argumentos_mostra_o_uso(capsys):
    assert main([]) == 1
    assert "uso:" in capsys.readouterr().out


def test_fragmento_inexistente_e_erro(trabalho_exemplo, dir_skill, capsys):
    assert main([str(trabalho_exemplo), str(dir_skill), "7"]) == 1
    assert capsys.readouterr().out.startswith("ERRO:")


def test_plano_inexistente_e_erro(tmp_path, dir_skill, capsys):
    assert main([str(tmp_path), str(dir_skill), "1"]) == 1
    assert capsys.readouterr().out.startswith("ERRO:")


def test_todos_sem_fragmentos_e_erro(tmp_path, dir_skill, capsys):
    (tmp_path / "plano.json").write_text("{}", encoding="utf-8")
    assert main([str(tmp_path), str(dir_skill), "--todos"]) == 1
    assert capsys.readouterr().out.startswith("ERRO:")


def test_bloco_melhorado_sem_a_lista_do_que_saiu_e_falha(trabalho_exemplo, dir_skill, capsys):
    (trabalho_exemplo / "anterior").mkdir()
    (trabalho_exemplo / "anterior" / "a2-1.html").write_text("<h2>x</h2>", encoding="utf-8")
    assert main([str(trabalho_exemplo), str(dir_skill), "1"]) == 1
    assert "FALHA: a2-1: bloco melhorado sem anterior\\saiu-a2-1.md" in capsys.readouterr().out
    (trabalho_exemplo / "anterior" / "saiu-a2-1.md").write_text("- Nada.\n", encoding="utf-8")
    assert main([str(trabalho_exemplo), str(dir_skill), "1"]) == 0
