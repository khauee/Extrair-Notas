"""Gera o .xlsx de controle. Valor e data são gravados como número e data de
verdade (dá para somar e filtrar no Excel); a chave fica como texto para o
Excel não transformá-la em notação científica."""
from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .modelos import ResultadoLote

MESES = ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO",
         "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]

COLUNAS = [("ITEM", 8), ("NOME DO FAVORECIDO", 45), ("ESPECIFICAÇÕES", 55),
           ("SECRETARIA", 22), ("LICITAÇÃO", 12), ("VALOR", 16),
           ("DATA DE EMISSÃO", 18), ("CHAVE DE ACESSO", 54)]

FORMATO_MOEDA = '"R$" #,##0.00'
LINHA_CABECALHO = 3
BORDA = Border(*(Side(style="thin"),) * 4)
AMARELO = PatternFill("solid", start_color="FFF2CC")


def titulo_padrao(resultado: ResultadoLote) -> str:
    meses = Counter((n.data_emissao.year, n.data_emissao.month)
                    for n in resultado.notas if n.data_emissao)
    if not meses:
        return "CONTROLE DE NOTAS FISCAIS"
    (ano, mes), _ = meses.most_common(1)[0]
    return f"CONTROLE DE NOTAS FISCAIS - {MESES[mes - 1]}/{ano}"


def gerar(resultado: ResultadoLote, destino: Path, titulo: str | None = None) -> Path:
    notas = sorted(resultado.notas, key=lambda n: (n.data_emissao or date.max, n.arquivo.lower()))

    wb = Workbook()
    ws = wb.active
    ws.title = "Notas"

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(COLUNAS))
    ws["A1"] = titulo or titulo_padrao(resultado)
    ws["A1"].font = Font(name="Calibri", size=14, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    for c, (nome, largura) in enumerate(COLUNAS, 1):
        cel = ws.cell(row=LINHA_CABECALHO, column=c, value=nome)
        cel.font = Font(name="Calibri", size=11, bold=True)
        cel.alignment = Alignment(horizontal="center", vertical="center")
        cel.border = BORDA
        ws.column_dimensions[get_column_letter(c)].width = largura

    for item, n in enumerate(notas, 1):
        linha = LINHA_CABECALHO + item
        valores = [item, n.favorecido, n.especificacao, n.secretaria, n.licitacao,
                   n.valor, n.data_emissao, n.chave_acesso]
        for c, v in enumerate(valores, 1):
            cel = ws.cell(row=linha, column=c, value=v)
            cel.font = Font(name="Calibri", size=11)
            cel.border = BORDA
            cel.alignment = Alignment(
                horizontal="left" if c in (2, 3) else "center", vertical="center",
                indent=1 if c in (2, 3) else 0)
            if n.precisa_revisao:
                cel.fill = AMARELO
        ws.cell(row=linha, column=6).number_format = FORMATO_MOEDA
        ws.cell(row=linha, column=7).number_format = "DD/MM/YYYY"
        ws.cell(row=linha, column=8).number_format = "@"

    ultima = LINHA_CABECALHO + len(notas)
    if notas:
        total = ultima + 1
        ws.cell(row=total, column=5, value="TOTAL").font = Font(bold=True)
        cel = ws.cell(row=total, column=6, value=f"=SUM(F{LINHA_CABECALHO + 1}:F{ultima})")
        cel.font = Font(bold=True)
        cel.number_format = FORMATO_MOEDA
        cel.alignment = Alignment(horizontal="center")
        ws.auto_filter.ref = f"A{LINHA_CABECALHO}:{get_column_letter(len(COLUNAS))}{ultima}"
    ws.freeze_panes = ws.cell(row=LINHA_CABECALHO + 1, column=1)

    _aba_revisao(wb, notas, resultado)

    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino


def _aba_revisao(wb: Workbook, notas, resultado: ResultadoLote) -> None:
    ws = wb.create_sheet("Revisão")
    for c, (nome, largura) in enumerate([("ARQUIVO", 40), ("ITEM", 8), ("MOTIVO", 100)], 1):
        cel = ws.cell(row=1, column=c, value=nome)
        cel.font = Font(bold=True)
        ws.column_dimensions[get_column_letter(c)].width = largura
    linha = 2
    for item, n in enumerate(notas, 1):
        for aviso in n.avisos:
            ws.append([n.arquivo, item, aviso])
            linha += 1
    for arquivo, motivo in resultado.falhas:
        ws.append([arquivo, "—", f"NÃO PROCESSADO: {motivo}"])
    if ws.max_row == 1:
        ws["A2"] = "Nenhuma pendência."
