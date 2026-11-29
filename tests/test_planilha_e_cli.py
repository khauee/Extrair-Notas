from datetime import date
from decimal import Decimal

from openpyxl import load_workbook

from extrair_notas import planilha
from extrair_notas.cli import main
from extrair_notas.modelos import Nota, ResultadoLote
from extrair_notas.processamento import processar_pasta


def test_planilha_grava_numero_data_e_texto(tmp_path):
    n = Nota(arquivo="a.pdf", favorecido="X", especificacao="Y", secretaria="SAUDE",
             licitacao="SIM", valor=Decimal("1234.56"), data_emissao=date(2026, 1, 5),
             chave_acesso="1" * 44)
    destino = planilha.gerar(ResultadoLote(notas=[n]), tmp_path / "s.xlsx")
    ws = load_workbook(destino)["Notas"]
    assert ws["A1"].value == "CONTROLE DE NOTAS FISCAIS - JANEIRO/2026"
    assert ws["F4"].value == 1234.56          # número, não texto
    assert ws["G4"].value.date() == date(2026, 1, 5)
    assert ws["H4"].value == "1" * 44         # texto: não vira notação científica
    assert ws["F5"].value == "=SUM(F4:F4)"


def test_notas_com_aviso_vao_para_aba_revisao(tmp_path):
    n = Nota(arquivo="ruim.pdf", avisos=["Valor não encontrado"])
    r = ResultadoLote(notas=[n], falhas=[("quebrado.pdf", "PDF corrompido")])
    wb = load_workbook(planilha.gerar(r, tmp_path / "s.xlsx"))
    linhas = list(wb["Revisão"].iter_rows(min_row=2, values_only=True))
    assert ("ruim.pdf", 1, "Valor não encontrado") in linhas
    assert any("PDF corrompido" in l[2] for l in linhas)


def test_pdf_corrompido_nao_derruba_o_lote(pasta_pdfs):
    (pasta_pdfs / "lixo.pdf").write_bytes(b"isso nao e um pdf")
    r = processar_pasta(pasta_pdfs, "regex")
    assert len(r.notas) == 2
    assert [f[0] for f in r.falhas] == ["lixo.pdf"]


def test_cli_regex_ponta_a_ponta(pasta_pdfs, tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    saida = tmp_path / "out" / "notas.xlsx"
    assert main(["--pdfs", str(pasta_pdfs), "--saida", str(saida)]) == 0
    ws = load_workbook(saida)["Notas"]
    valores = sorted(ws.cell(row=r, column=6).value for r in (4, 5))
    assert valores == [950, 4500]
    assert "0 falha(s)" in capsys.readouterr().out


def test_cli_modo_ia_sem_projeto_da_erro_claro(pasta_pdfs, tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    assert main(["--pdfs", str(pasta_pdfs), "--saida", str(tmp_path / "x.xlsx"),
                 "--modo", "ia"]) == 2
    assert "GOOGLE_CLOUD_PROJECT" in capsys.readouterr().err


def test_cli_pasta_inexistente(tmp_path, capsys):
    assert main(["--pdfs", str(tmp_path / "nao_existe")]) == 2


def test_modo_ambos_sinaliza_quando_ia_discorda_do_regex(pasta_pdfs):
    from extrair_notas import extrator_regex
    from extrair_notas.config import Config
    from extrair_notas.extrator_ia import ExtratorIA
    from extrair_notas.texto_pdf import extrair_texto

    class IaQueErra(ExtratorIA):
        def extrair(self, caminho):
            nota = extrator_regex.extrair(extrair_texto(caminho), caminho.name)
            nota.avisos.clear()
            nota.valor = Decimal("1.00")  # a "IA" errou o valor
            return nota

    r = processar_pasta(pasta_pdfs, "ambos", IaQueErra(Config(projeto="p")))
    assert len(r.para_revisar) == 2
    assert all(any("Valor diverge" in a for a in n.avisos) for n in r.notas)
