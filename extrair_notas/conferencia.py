"""Validações e conferência cruzada. Tudo aqui devolve *avisos* em texto."""
from __future__ import annotations

from datetime import date

from . import secretarias
from .modelos import Nota
from .utils import formatar_brl

_ORGAOS = ("PREFEITURA", "FUNDO MUNICIPAL", "SECRETARIA")


def validar(nota: Nota, hoje: date | None = None) -> None:
    hoje = hoje or date.today()
    if nota.valor is None:
        nota.avisos.append("Valor não encontrado")
    elif nota.valor <= 0:
        nota.avisos.append(f"Valor inválido: {formatar_brl(nota.valor)}")

    if not nota.favorecido:
        nota.avisos.append("Favorecido não identificado")
    elif any(o in nota.favorecido for o in _ORGAOS):
        nota.avisos.append("Favorecido parece ser o órgão público, não o fornecedor")

    if nota.data_emissao is None:
        nota.avisos.append("Data de emissão não identificada")
    elif nota.data_emissao > hoje:
        nota.avisos.append("Data de emissão no futuro")
    elif nota.data_emissao.year < 2000:
        nota.avisos.append("Data de emissão anterior a 2000")

    if nota.secretaria in (None, secretarias.REVISAO_MANUAL):
        nota.avisos.append("Secretaria não identificada")

    if nota.licitacao is None:
        nota.avisos.append("Licitação não identificada")


def conferir(ia: Nota, regex: Nota) -> None:
    """Compara só os campos objetivos (valor, data, chave). Divergência = revisar."""
    if ia.valor is not None and regex.valor is not None and ia.valor != regex.valor:
        ia.avisos.append(
            f"Valor diverge: IA {formatar_brl(ia.valor)} × regex {formatar_brl(regex.valor)}")
    if ia.data_emissao and regex.data_emissao and ia.data_emissao != regex.data_emissao:
        ia.avisos.append(
            f"Data diverge: IA {ia.data_emissao:%d/%m/%Y} × regex {regex.data_emissao:%d/%m/%Y}")
    if ia.chave_acesso and regex.chave_acesso and ia.chave_acesso != regex.chave_acesso:
        ia.avisos.append("Chave de acesso diverge entre IA e regex")


def marcar_duplicadas(notas: list[Nota]) -> None:
    vistas_chave: dict[str, Nota] = {}
    vistas_conteudo: dict[tuple, Nota] = {}
    for n in notas:
        if n.chave_acesso:
            if n.chave_acesso in vistas_chave:
                n.avisos.append(f"Chave repetida (igual a {vistas_chave[n.chave_acesso].arquivo})")
            else:
                vistas_chave[n.chave_acesso] = n
        elif n.favorecido and n.valor is not None and n.data_emissao:
            k = (n.favorecido, n.valor, n.data_emissao)
            if k in vistas_conteudo:
                n.avisos.append(
                    f"Possível duplicada (mesmo favorecido, valor e data de {vistas_conteudo[k].arquivo})")
            else:
                vistas_conteudo[k] = n
