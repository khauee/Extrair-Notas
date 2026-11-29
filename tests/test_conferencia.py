from datetime import date
from decimal import Decimal

from extrair_notas import conferencia
from extrair_notas.modelos import Nota


def nota(**kw):
    base = dict(arquivo="a.pdf", favorecido="EMPRESA X LTDA", secretaria="SAUDE",
                licitacao="SIM", valor=Decimal("100.00"), data_emissao=date(2026, 1, 5))
    base.update(kw)
    return Nota(**base)


def test_nota_completa_nao_tem_aviso():
    n = nota()
    conferencia.validar(n, hoje=date(2026, 2, 1))
    assert n.avisos == []


def test_campos_ausentes_geram_avisos():
    n = nota(valor=None, favorecido=None, data_emissao=None, secretaria="REVISAO MANUAL")
    conferencia.validar(n)
    assert len(n.avisos) == 4


def test_valor_zero_data_futura_e_favorecido_orgao():
    n = nota(valor=Decimal("0"), data_emissao=date(2030, 1, 1),
             favorecido="FUNDO MUNICIPAL DE SAUDE")
    conferencia.validar(n, hoje=date(2026, 2, 1))
    assert len(n.avisos) == 3


def test_divergencia_entre_ia_e_regex_e_sinalizada():
    ia, rx = nota(), nota(valor=Decimal("90.00"))
    conferencia.conferir(ia, rx)
    assert any("Valor diverge" in a for a in ia.avisos)


def test_sem_divergencia_ou_sem_dado_do_regex_nao_avisa():
    ia = nota()
    conferencia.conferir(ia, nota())
    conferencia.conferir(ia, nota(valor=None))
    assert ia.avisos == []


def test_duplicadas_por_chave_e_por_conteudo():
    a, b = nota(arquivo="a", chave_acesso="1" * 44), nota(arquivo="b", chave_acesso="1" * 44)
    c, d = nota(arquivo="c"), nota(arquivo="d")
    conferencia.marcar_duplicadas([a, b, c, d])
    assert not a.avisos and "Chave repetida" in b.avisos[0]
    assert not c.avisos and "duplicada" in d.avisos[0]
