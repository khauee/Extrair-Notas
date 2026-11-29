"""Lista única de secretarias e das palavras que identificam cada uma."""
from __future__ import annotations

import re

REVISAO_MANUAL = "REVISAO MANUAL"

SECRETARIAS_VALIDAS = frozenset(
    {"SAUDE", "EDUCACAO", "ACAO SOCIAL", "INFRAESTRUTURA",
     "ADMINISTRACAO", "AGRICULTURA", REVISAO_MANUAL}
)

# A ordem importa: a primeira regra que casar vence.
REGRAS: list[tuple[tuple[str, ...], str]] = [
    (("FMS", "SAUDE", "UBS", "HOSPITAL", "POSTO DE SAUDE"), "SAUDE"),
    (("FMAS", "ASSISTENCIA SOCIAL", "ACAO SOCIAL", "CRAS"), "ACAO SOCIAL"),
    (("FME", "FUNDEB", "EDUCACAO", "ESCOLA", "CRECHE"), "EDUCACAO"),
    (("INFRAESTRUTURA", "OBRAS", "TRANSPORTES"), "INFRAESTRUTURA"),
    (("ADMINISTRACAO", "FINANCAS", "GABINETE"), "ADMINISTRACAO"),
    (("AGRICULTURA",), "AGRICULTURA"),
]


def classificar(trecho_normalizado: str) -> str | None:
    """Recebe texto já normalizado (maiúsculo, sem acento) e devolve a secretaria."""
    for termos, secretaria in REGRAS:
        for termo in termos:
            if re.search(rf"\b{re.escape(termo)}\b", trecho_normalizado):
                return secretaria
    return None
