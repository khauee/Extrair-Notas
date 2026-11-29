"""Orquestra a leitura de uma pasta de PDFs."""
from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Callable

from . import conferencia, extrator_regex
from .extrator_ia import ExtratorIA
from .modelos import ResultadoLote
from .texto_pdf import ErroOCR, extrair_texto

log = logging.getLogger(__name__)

MODOS = ("regex", "ia", "ambos")


def listar_pdfs(pasta: Path) -> list[Path]:
    return sorted((p for p in pasta.iterdir() if p.suffix.lower() == ".pdf"),
                  key=lambda p: p.name.lower())


def processar_pasta(pasta: Path, modo: str, extrator_ia: ExtratorIA | None = None,
                    pausa: float = 0.0,
                    progresso: Callable[[int, int, str], None] | None = None,
                    dormir: Callable[[float], None] = time.sleep) -> ResultadoLote:
    if modo not in MODOS:
        raise ValueError(f"modo inválido: {modo!r} (use {', '.join(MODOS)})")
    if modo in ("ia", "ambos") and extrator_ia is None:
        raise ValueError("modo com IA exige um ExtratorIA")

    resultado = ResultadoLote()
    pdfs = listar_pdfs(pasta)
    for i, pdf in enumerate(pdfs, 1):
        if progresso:
            progresso(i, len(pdfs), pdf.name)
        try:
            resultado.notas.append(_processar_um(pdf, modo, extrator_ia))
        except Exception as e:  # um PDF ruim não pode derrubar o lote inteiro
            log.error("%s: %s", pdf.name, e)
            resultado.falhas.append((pdf.name, str(e)))
        if pausa and modo != "regex" and i < len(pdfs):
            dormir(pausa)

    conferencia.marcar_duplicadas(resultado.notas)
    return resultado


def _processar_um(pdf: Path, modo: str, extrator_ia: ExtratorIA | None):
    nota_regex = None
    try:
        nota_regex = extrator_regex.extrair(extrair_texto(pdf), pdf.name)
    except ErroOCR:
        if modo == "regex":
            raise
        log.info("%s: sem texto para conferir; seguindo só com a IA", pdf.name)

    if modo == "regex":
        nota = nota_regex
    else:
        nota = extrator_ia.extrair(pdf)
        if modo == "ambos" and nota_regex is not None:
            conferencia.conferir(nota, nota_regex)

    conferencia.validar(nota)
    return nota
