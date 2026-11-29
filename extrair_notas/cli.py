"""Linha de comando: python -m extrair_notas --pdfs pdfs --saida planilhas/notas.xlsx"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__, planilha
from .config import Config
from .extrator_ia import ExtratorIA
from .processamento import listar_pdfs, processar_pasta


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="extrair_notas",
        description="Extrai dados de notas fiscais em PDF e gera uma planilha de controle.")
    p.add_argument("--pdfs", type=Path, default=Path("pdfs"),
                   help="pasta com os PDFs (padrão: ./pdfs)")
    p.add_argument("--saida", type=Path, default=Path("planilhas/notas.xlsx"),
                   help="arquivo .xlsx de saída (padrão: ./planilhas/notas.xlsx)")
    p.add_argument("--modo", choices=["auto", "regex", "ia", "ambos"], default="auto",
                   help="regex = offline; ia = Gemini; ambos = Gemini conferido pelo regex. "
                        "auto = 'ambos' se houver projeto Google configurado, senão 'regex'")
    p.add_argument("--titulo", help="título da planilha (padrão: mês/ano mais comum das notas)")
    p.add_argument("--orgao", help="nome do órgão, usado no prompt da IA")
    p.add_argument("--modelo", help="modelo Gemini (padrão: variável GEMINI_MODEL)")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(message)s")

    config = Config.do_ambiente()
    if args.orgao:
        config = replace(config, orgao=args.orgao)
    if args.modelo:
        config = replace(config, modelo=args.modelo)

    modo = args.modo
    if modo == "auto":
        modo = "ambos" if config.ia_disponivel else "regex"
        if modo == "regex":
            print("GOOGLE_CLOUD_PROJECT não definido: usando só o extrator regex (offline).")
    if modo in ("ia", "ambos") and not config.ia_disponivel:
        print("Erro: o modo com IA exige GOOGLE_CLOUD_PROJECT (veja .env.example).",
              file=sys.stderr)
        return 2

    if not args.pdfs.is_dir():
        print(f"Erro: a pasta '{args.pdfs}' não existe.", file=sys.stderr)
        return 2
    if not listar_pdfs(args.pdfs):
        print(f"Nenhum PDF encontrado em '{args.pdfs}'.", file=sys.stderr)
        return 1

    extrator = ExtratorIA(config) if modo in ("ia", "ambos") else None
    resultado = processar_pasta(
        args.pdfs, modo, extrator, pausa=config.pausa_entre_arquivos,
        progresso=lambda i, total, nome: print(f"[{i}/{total}] {nome}"))

    destino = planilha.gerar(resultado, args.saida, args.titulo)
    revisar = len(resultado.para_revisar)
    print(f"\nPlanilha gerada: {destino}")
    print(f"  {len(resultado.notas)} nota(s) lida(s), {revisar} para revisar "
          f"(linhas amarelas / aba 'Revisão'), {len(resultado.falhas)} falha(s).")
    return 0
