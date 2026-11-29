"""Funções pequenas e puras de normalização e conversão (fáceis de testar)."""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

TAMANHOS_CHAVE = (44, 50)  # NF-e = 44 dígitos; NFS-e nacional = 50 dígitos

REGEX_VALOR = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+),(\d{2})(?!\d)")
REGEX_DATA = re.compile(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)")


def normalizar(texto: str) -> str:
    """Maiúsculas e sem acento, mantendo o MESMO tamanho do texto de entrada.

    Como cada caractere vira exatamente um caractere, uma posição achada no
    texto normalizado vale também no original. Assim dá para procurar sem se
    preocupar com acento e devolver o trecho original, acentuado.
    Pré-condição: o texto já está em NFC (``unicodedata.normalize("NFC", ...)``).
    """
    saida = []
    for c in texto:
        base = unicodedata.normalize("NFD", c)[0]
        maiuscula = base.upper()
        saida.append(maiuscula if len(maiuscula) == 1 else base)
    return "".join(saida)


def parse_valor(texto) -> Decimal | None:
    """'R$ 1.234,56' -> Decimal('1234.56'). Aceita também int/float/Decimal."""
    if texto is None:
        return None
    if isinstance(texto, bool):
        return None
    if isinstance(texto, (int, float, Decimal)):
        try:
            return Decimal(str(texto)).quantize(Decimal("0.01"))
        except InvalidOperation:
            return None
    m = REGEX_VALOR.search(str(texto))
    if not m:
        return None
    return Decimal(m.group(1).replace(".", "") + "." + m.group(2))


def parse_data(texto) -> date | None:
    """'05/01/2026' ou '2026-01-05' -> date. Data impossível vira None."""
    if not texto:
        return None
    s = str(texto).strip()
    m = REGEX_DATA.search(s)
    try:
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return None


def limpar_chave(texto) -> str | None:
    """Mantém só os dígitos; devolve None se o tamanho não for de uma chave válida."""
    if not texto:
        return None
    digitos = re.sub(r"\D", "", str(texto))
    return digitos if len(digitos) in TAMANHOS_CHAVE else None


def encurtar(texto: str, limite: int = 80) -> str:
    """Corta em fronteira de palavra, sem passar de ``limite`` caracteres."""
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) <= limite:
        return texto
    corte = texto[:limite].rsplit(" ", 1)[0]
    return corte.rstrip(" ,;-") + "…"


def formatar_brl(valor: Decimal | None) -> str:
    if valor is None:
        return "—"
    inteiro = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {inteiro}"
