import json
from decimal import Decimal
from pathlib import Path

import pytest
from google.genai import errors

from extrair_notas.config import Config
from extrair_notas.extrator_ia import (ErroIA, ExtratorIA, interpretar_resposta,
                                       nota_de_dados)

BOM = {"favorecido": "Clinica Exemplo Ltda", "especificacao": "consulta",
       "secretaria": "SAUDE", "licitacao": "SIM", "valor": "R$ 4.500,00",
       "data_emissao": "05/01/2026", "chave_acesso": "1" * 44}


class RespostaFalsa:
    def __init__(self, texto):
        self.text = texto


class ClienteFalso:
    """Imita client.models.generate_content com uma fila de respostas/erros."""

    def __init__(self, *fila):
        self.fila = list(fila)
        self.chamadas = 0
        self.models = self

    def generate_content(self, **kwargs):
        self.chamadas += 1
        item = self.fila.pop(0)
        if isinstance(item, Exception):
            raise item
        return RespostaFalsa(item)


def erro_api(codigo):
    return errors.ClientError(codigo, {"error": {"message": "x", "status": "X"}})


@pytest.fixture
def pdf(tmp_path) -> Path:
    p = tmp_path / "n.pdf"
    p.write_bytes(b"%PDF-1.4 falso")
    return p


def extrator(cliente, esperas):
    cfg = Config(projeto="p", max_tentativas=3, espera_base=2.0)
    return ExtratorIA(cfg, client=cliente, dormir=esperas.append)


def test_interpretar_json_puro_cercado_e_lista():
    assert interpretar_resposta('{"a": 1}') == {"a": 1}
    assert interpretar_resposta('```json\n{"a": 1}\n```') == {"a": 1}
    assert interpretar_resposta('[{"a": 1}]') == {"a": 1}
    with pytest.raises(ValueError):
        interpretar_resposta("[]")


def test_nota_de_dados_converte_tipos():
    n = nota_de_dados(BOM, "n.pdf")
    assert n.valor == Decimal("4500.00")
    assert n.favorecido == "CLINICA EXEMPLO LTDA"
    assert n.avisos == []


def test_nota_de_dados_nao_confia_em_campos_ruins():
    n = nota_de_dados({**BOM, "valor": "abc", "secretaria": "MARTE",
                       "chave_acesso": "123"}, "n.pdf")
    assert n.valor is None
    assert n.secretaria == "REVISAO MANUAL"
    assert n.chave_acesso is None
    assert len(n.avisos) == 3


def test_extrair_sucesso(pdf):
    esperas = []
    nota = extrator(ClienteFalso(json.dumps(BOM)), esperas).extrair(pdf)
    assert nota.valor == Decimal("4500.00") and esperas == []


def test_429_tenta_de_novo_com_espera_crescente(pdf):
    esperas = []
    cliente = ClienteFalso(erro_api(429), erro_api(429), json.dumps(BOM))
    extrator(cliente, esperas).extrair(pdf)
    assert cliente.chamadas == 3
    assert esperas == [2.0, 4.0]


def test_erro_que_nao_adianta_repetir_falha_na_hora(pdf):
    cliente = ClienteFalso(erro_api(400))
    with pytest.raises(ErroIA):
        extrator(cliente, []).extrair(pdf)
    assert cliente.chamadas == 1


def test_json_invalido_repete_e_depois_desiste(pdf):
    cliente = ClienteFalso("não é json", "{quebrado", "ainda não")
    with pytest.raises(ErroIA, match="3 tentativas"):
        extrator(cliente, []).extrair(pdf)
    assert cliente.chamadas == 3
