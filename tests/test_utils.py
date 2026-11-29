from datetime import date
from decimal import Decimal

from extrair_notas.utils import (encurtar, formatar_brl, limpar_chave, normalizar,
                                 parse_data, parse_valor)


def test_normalizar_mantem_tamanho_e_tira_acento():
    t = "Saúde e Educação — ÇÃO"
    n = normalizar(t)
    assert n == "SAUDE E EDUCACAO — CAO"
    assert len(n) == len(t)


def test_parse_valor_formatos():
    assert parse_valor("R$ 1.234,56") == Decimal("1234.56")
    assert parse_valor("950,00") == Decimal("950.00")
    assert parse_valor("R$ 0,00") == Decimal("0.00")
    assert parse_valor(1234.5) == Decimal("1234.50")
    assert parse_valor("sem número") is None
    assert parse_valor(None) is None


def test_parse_valor_nao_confunde_data_ou_cnpj():
    assert parse_valor("05/01/2026") is None
    assert parse_valor("00.000.000/0001-00") is None


def test_parse_data():
    assert parse_data("05/01/2026") == date(2026, 1, 5)
    assert parse_data("2026-01-05") == date(2026, 1, 5)
    assert parse_data("31/02/2026") is None  # data impossível
    assert parse_data("NAO IDENTIFICADO") is None


def test_limpar_chave():
    assert limpar_chave("1" * 44) == "1" * 44
    assert limpar_chave(" ".join(["1234"] * 11)) == "1234" * 11
    assert limpar_chave("1" * 50) == "1" * 50
    assert limpar_chave("12345") is None
    assert limpar_chave("NAO POSSUI") is None


def test_encurtar_e_formatar():
    assert encurtar("uma frase curta") == "uma frase curta"
    assert len(encurtar("palavra " * 30, 40)) <= 41
    assert formatar_brl(Decimal("1234.5")) == "R$ 1.234,50"
