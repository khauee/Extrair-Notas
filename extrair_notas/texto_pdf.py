"""Leitura do texto de um PDF, com OCR como plano B para PDFs escaneados."""
from __future__ import annotations

import os
import unicodedata
from pathlib import Path

import pdfplumber


class ErroOCR(RuntimeError):
    """O PDF não tem texto e o OCR não está disponível."""


def extrair_texto(caminho: Path) -> str:
    """Devolve o texto do PDF em NFC (necessário para o ``normalizar`` alinhado)."""
    partes: list[str] = []
    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            partes.append(pagina.extract_text() or "")
        texto = "\n".join(partes)
        if not texto.strip():
            texto = _ocr(pdf)
    return unicodedata.normalize("NFC", texto)


def _ocr(pdf: "pdfplumber.PDF") -> str:
    try:
        import pytesseract
    except ImportError as e:
        raise ErroOCR(
            "PDF sem texto (provavelmente escaneado) e o pytesseract não está instalado."
        ) from e
    if os.environ.get("TESSERACT_CMD"):
        pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]
    try:
        return "\n".join(
            pytesseract.image_to_string(p.to_image(resolution=300).original, lang="por")
            for p in pdf.pages
        )
    except pytesseract.TesseractNotFoundError as e:
        raise ErroOCR("Tesseract não encontrado. Defina TESSERACT_CMD no .env.") from e
