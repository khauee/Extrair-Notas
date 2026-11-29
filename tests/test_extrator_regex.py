from datetime import date
from decimal import Decimal

from exemplos.gerar_exemplos import CHAVE_FICTICIA
from extrair_notas import extrator_regex

NFSE_TXT = """DANFSe v1.0
Chave de Acesso da NFS-e
{chave}
Data e Hora da Emissão da NFS-e 05/01/2026 10:32:11
EMITENTE DA NFS-e
CNPJ / CPF / NIF 00.000.000/0001-00
Nome / Nome Empresarial
Clínica Exemplo Saúde Ltda
TOMADOR DO SERVIÇO
Nome / Nome Empresarial
FUNDO MUNICIPAL DE SAUDE DE CIDADE EXEMPLO
Descrição do Serviço
Consulta médica
VALORES DA NFS-e
Valor do Serviço Desconto Incondicionado
R$ 4.500,00 R$ 0,00
Valor Líquido da NFS-e
R$ 4.275,00
""".format(chave=CHAVE_FICTICIA)


def test_nfse_prioriza_valor_do_servico_e_ignora_liquido():
    n = extrator_regex.extrair(NFSE_TXT, "x.pdf")
    assert n.valor == Decimal("4500.00")
    assert n.data_emissao == date(2026, 1, 5)
    assert n.chave_acesso == CHAVE_FICTICIA
    assert n.secretaria == "SAUDE"
    assert n.licitacao == "SIM"


def test_mantem_acentos_no_texto_extraido():
    n = extrator_regex.extrair(NFSE_TXT, "x.pdf")
    assert n.especificacao == "CONSULTA MÉDICA"
    assert n.favorecido == "CLÍNICA EXEMPLO SAÚDE LTDA"


def test_nfa_usa_liquido_do_rodape_e_nao_exige_licitacao():
    txt = """NOTA FISCAL DE SERVIÇOS AVULSA - NFA
PRESTADOR DO SERVIÇO
Nome: JOAO DA SILVA Endereço: RUA X
CPF: 000.000.000-00
DESCONTOS NA FONTE
Valor Bruto 1.000,00
LÍQUIDO 950,00
"""
    n = extrator_regex.extrair(txt, "x.pdf")
    assert n.valor == Decimal("950.00")
    assert n.favorecido == "JOAO DA SILVA"
    assert n.licitacao == "NAO"


def test_nota_comum_usa_valor_total_da_nota():
    txt = "Razão Social: Papelaria Exemplo Ltda\nVALOR TOTAL DA NOTA R$ 321,90\n"
    n = extrator_regex.extrair(txt, "x.pdf")
    assert n.valor == Decimal("321.90")
    assert n.favorecido == "PAPELARIA EXEMPLO LTDA"


def test_sem_valor_devolve_none_em_vez_de_chutar_o_maior_numero():
    txt = "Total de tributos 9.999,99\nbase 12.345,00\n"
    assert extrator_regex.extrair(txt, "x.pdf").valor is None


def test_secretaria_pelo_tomador_e_nao_pelo_nome_do_fornecedor():
    txt = ("Nome / Nome Empresarial\nCLINICA SAUDE TOTAL LTDA\n"
           "TOMADOR DO SERVICO\nSECRETARIA MUNICIPAL DE EDUCACAO\n")
    assert extrator_regex.extrair(txt, "x.pdf").secretaria == "EDUCACAO"


def test_favorecido_heuristico_gera_aviso():
    txt = "PREFEITURA MUNICIPAL DE EXEMPLO\nFORNECEDORA DE MATERIAIS LTDA\n"
    n = extrator_regex.extrair(txt, "x.pdf")
    assert n.favorecido == "FORNECEDORA DE MATERIAIS LTDA"
    assert any("inferido" in a for a in n.avisos)
