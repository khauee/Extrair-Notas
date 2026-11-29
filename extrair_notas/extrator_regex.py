"""Extrator determinístico (sem internet, sem custo).

Serve a dois propósitos: funcionar sozinho quando não há IA configurada e
*conferir* o que a IA devolveu. Quando não tem certeza, devolve ``None`` e
registra um aviso, em vez de chutar um valor.
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

from . import secretarias
from .modelos import Nota
from .utils import (REGEX_DATA, REGEX_VALOR, encurtar, limpar_chave, normalizar,
                    parse_data, parse_valor)

_PALAVRAS_LICITACAO = ("PREGAO", "DISPENSA", "EMPENHO", "CONTRATO")
_NAO_E_FAVORECIDO = ("PREFEITURA", "MUNICIPIO", "SECRETARIA", "FUNDO MUNICIPAL")


# ---------------------------------------------------------------- valor ----

def _numero_apos(norm: str, texto: str, rotulo: str, janela: int = 90) -> Decimal | None:
    """Primeiro valor em R$ que aparece depois de ``rotulo`` (na mesma linha ou
    na seguinte, como nos quadros de DANFSe em que os rótulos vêm numa linha e
    os números na de baixo)."""
    m = re.search(rotulo, norm)
    if not m:
        return None
    achado = REGEX_VALOR.search(texto, m.end(), m.end() + janela)
    return parse_valor(achado.group(0)) if achado else None


def extrair_valor(texto: str, norm: str) -> Decimal | None:
    # 1) "Valor do Serviço" (ignora o "Valor Líquido da NFS-e" de propósito)
    v = _numero_apos(norm, texto, r"VALOR DO SERVICO")
    if v is not None:
        return v
    # 2) NFA de prefeitura: quadro "DESCONTOS NA FONTE" -> valor LÍQUIDO no rodapé
    if "DESCONTOS NA FONTE" in norm:
        ultimos = list(re.finditer(r"LIQUIDO", norm))
        for m in reversed(ultimos):
            achado = REGEX_VALOR.search(texto, m.end(), m.end() + 40)
            if achado:
                return parse_valor(achado.group(0))
    # 3) Nota comum
    return _numero_apos(norm, texto, r"VALOR TOTAL DA NOTA|VALOR TOTAL DA NFS-?E|TOTAL DA NOTA")


# -------------------------------------------------------- outros campos ----

def extrair_favorecido(texto: str, norm: str) -> tuple[str | None, bool]:
    """Devolve (nome, inferido). ``inferido`` = veio do plano C, menos confiável."""
    linhas = texto.splitlines()
    linhas_norm = [normalizar(l) for l in linhas]

    # DANFSe nacional: o nome vem na linha seguinte ao rótulo (1ª ocorrência = emitente)
    for i, ln in enumerate(linhas_norm):
        if "NOME / NOME EMPRESARIAL" in ln and i + 1 < len(linhas):
            nome = re.sub(r"^\d[\d./-]*\s*", "", linhas[i + 1].strip())
            if len(nome) > 3:
                return nome.upper(), False

    # "PRESTADOR DO SERVIÇO ... Nome: FULANO Endereço: ..."
    m = re.search(r"PRESTADOR DO SERVICO.{0,200}?NOME\s*:\s*(.+)", norm, re.DOTALL)
    if m:
        ini = m.start(1)
        linha_ate = norm.find("\n", ini)
        trecho = texto[ini: linha_ate if linha_ate != -1 else len(texto)]
        trecho_norm = norm[ini: ini + len(trecho)]
        corte = re.search(r"ENDERECO|CPF|CNPJ|INSCRICAO|EMAIL|BAIRRO|CIDADE", trecho_norm)
        nome = trecho[: corte.start()] if corte else trecho
        if nome.strip():
            return nome.strip().upper(), False

    m = re.search(r"RAZAO SOCIAL\s*:\s*(.+)", norm)
    if m:
        return texto[m.start(1): m.end(1)].strip().upper(), False

    # Plano C: primeira linha longa em maiúsculas que não seja o órgão público
    for original, ln in list(zip(linhas, linhas_norm))[:40]:
        s = original.strip()
        if s.isupper() and len(s) > 15 and not any(p in ln for p in _NAO_E_FAVORECIDO):
            return s, True
    return None, False


def extrair_especificacao(texto: str, norm: str) -> str | None:
    m = re.search(
        r"DESCRICAO DO SERVICO\s*:?(.+?)(?:OUTRAS INFORMACOES|VALOR|IMPOSTOS|DESCONTOS|TOTAL|$)",
        norm, re.DOTALL)
    if m:
        bruto = texto[m.start(1): m.end(1)]
        if bruto.strip():
            return encurtar(bruto, 80).upper()
    m = re.search(r"^\s*(\d+\.\d+\s*-\s*[^\n]+)", texto, re.MULTILINE)
    return encurtar(m.group(1), 80).upper() if m else None


def extrair_secretaria(norm: str) -> str | None:
    for rotulo in ("TOMADOR", "DESTINATARIO"):
        i = norm.find(rotulo)
        if i != -1:
            achou = secretarias.classificar(norm[i: i + 400])
            if achou:
                return achou
    m = re.search(
        r"(?:SECRETARIA\s+(?:MUNICIPAL\s+)?DE|FUNDO\s+MUNICIPAL\s+DE)\s+([A-Z ]{3,60})", norm)
    return secretarias.classificar(m.group(1)) if m else None


def extrair_data(texto: str, norm: str):
    m = re.search(r"EMISSAO|EMITIDA EM", norm)
    if m:
        achada = REGEX_DATA.search(texto, m.end(), m.end() + 80)
        if achada:
            return parse_data(achada.group(0))
    return None


def extrair_chave(texto: str, norm: str) -> str | None:
    m = re.search(r"CHAVE DE ACESSO", norm)
    if m:
        trecho = texto[m.end(): m.end() + 160]
        achada = re.search(r"(?<!\d)\d[\d .]{42,70}\d(?!\d)", trecho)
        if achada:
            return limpar_chave(achada.group(0))
    achada = re.search(r"(?<!\d)(?:\d{4}[ .]?){10}\d{4}(?!\d)|(?<!\d)\d{50}(?!\d)", texto)
    return limpar_chave(achada.group(0)) if achada else None


def inferir_licitacao(norm: str, chave: str | None) -> str:
    if "NOTA FISCAL DE SERVICOS AVULSA" in norm or re.search(r"\bNFA\b", norm):
        return "NAO"
    m = re.search(r"(?:PRESTADOR|EMITENTE).{0,600}", norm, re.DOTALL)
    if m:
        janela = m.group(0)
        so_cpf = re.search(r"CPF\s*:?\s*\d{3}\.?\d{3}\.?\d{3}-?\d{2}", janela)
        tem_cnpj = re.search(r"\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}", janela)
        if so_cpf and not tem_cnpj:
            return "NAO"
    if chave or any(p in norm for p in _PALAVRAS_LICITACAO):
        return "SIM"
    return "NAO"


# ------------------------------------------------------------- entrada ----

def extrair(texto: str, arquivo: str) -> Nota:
    texto = unicodedata.normalize("NFC", texto)
    norm = normalizar(texto)
    nota = Nota(arquivo=arquivo)

    nota.favorecido, inferido = extrair_favorecido(texto, norm)
    if inferido:
        nota.avisos.append("Favorecido inferido por heurística; confira o nome")
    nota.especificacao = extrair_especificacao(texto, norm)
    nota.secretaria = extrair_secretaria(norm)
    nota.valor = extrair_valor(texto, norm)
    nota.data_emissao = extrair_data(texto, norm)
    nota.chave_acesso = extrair_chave(texto, norm)
    nota.licitacao = inferir_licitacao(norm, nota.chave_acesso)
    return nota
