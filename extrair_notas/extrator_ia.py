"""Extração com Gemini (Vertex AI) usando a SDK atual, ``google-genai``.

A SDK antiga (``vertexai.generative_models``) foi removida em 24/06/2026.
"""
from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Callable

from . import secretarias
from .config import Config
from .modelos import Nota
from .prompt_ia import (ESQUEMA_RESPOSTA, INSTRUCAO_USUARIO,
                        montar_instrucao_sistema)
from .utils import limpar_chave, parse_data, parse_valor

log = logging.getLogger(__name__)

CODIGOS_COM_NOVA_TENTATIVA = {429, 500, 503, 504}


class ErroIA(RuntimeError):
    """Falha ao obter uma resposta utilizável da IA."""


def interpretar_resposta(texto: str) -> dict[str, Any]:
    """Aceita JSON puro, JSON dentro de ```json``` ou uma lista com 1 objeto."""
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
    dados = json.loads(texto)
    if isinstance(dados, list):
        if not dados:
            raise ValueError("a IA devolveu uma lista vazia")
        dados = dados[0]
    if not isinstance(dados, dict):
        raise ValueError(f"esperava um objeto JSON, veio {type(dados).__name__}")
    return dados


def nota_de_dados(dados: dict[str, Any], arquivo: str) -> Nota:
    """Converte o JSON da IA em ``Nota``, sem confiar cegamente em nenhum campo."""
    nota = Nota(arquivo=arquivo)

    def texto(chave: str) -> str | None:
        v = dados.get(chave)
        v = str(v).strip().upper() if v is not None else ""
        return v or None

    nota.favorecido = texto("favorecido")
    nota.especificacao = texto("especificacao")

    sec = texto("secretaria")
    if sec in secretarias.SECRETARIAS_VALIDAS:
        nota.secretaria = sec
    else:
        nota.secretaria = secretarias.REVISAO_MANUAL
        if sec:
            nota.avisos.append(f"Secretaria desconhecida devolvida pela IA: {sec}")

    lic = texto("licitacao")
    nota.licitacao = lic if lic in ("SIM", "NAO") else None

    bruto = dados.get("valor")
    nota.valor = parse_valor(bruto)
    if bruto not in (None, "") and nota.valor is None:
        nota.avisos.append(f"Valor ilegível na resposta da IA: {bruto!r}")

    bruto = dados.get("data_emissao")
    nota.data_emissao = parse_data(bruto)
    if bruto not in (None, "", "NAO IDENTIFICADO") and nota.data_emissao is None:
        nota.avisos.append(f"Data ilegível na resposta da IA: {bruto!r}")

    bruto = dados.get("chave_acesso")
    nota.chave_acesso = limpar_chave(bruto)
    if bruto not in (None, "", "NAO POSSUI") and nota.chave_acesso is None:
        nota.avisos.append("Chave de acesso com tamanho inválido (esperado 44 ou 50 dígitos)")
    return nota


class ExtratorIA:
    def __init__(self, config: Config, client: Any = None,
                 dormir: Callable[[float], None] = time.sleep):
        self._config = config
        self._client = client
        self._dormir = dormir  # injetável: os testes não precisam esperar de verdade

    def _cliente(self):
        if self._client is None:
            from google import genai  # import tardio: o modo regex não exige a SDK

            self._client = genai.Client(
                vertexai=True,
                project=self._config.projeto,
                location=self._config.localizacao,
            )
        return self._client

    def extrair(self, caminho: Path) -> Nota:
        resposta = self._chamar(caminho.read_bytes(), caminho.name)
        return nota_de_dados(resposta, caminho.name)

    def _chamar(self, pdf: bytes, nome: str) -> dict[str, Any]:
        from google.genai import errors, types

        cfg = self._config
        config = types.GenerateContentConfig(
            system_instruction=montar_instrucao_sistema(cfg.orgao),
            temperature=0,
            response_mime_type="application/json",
            response_schema=ESQUEMA_RESPOSTA,
        )
        conteudo = [types.Part.from_bytes(data=pdf, mime_type="application/pdf"),
                    INSTRUCAO_USUARIO]

        ultimo_erro: Exception | None = None
        for tentativa in range(1, cfg.max_tentativas + 1):
            try:
                resp = self._cliente().models.generate_content(
                    model=cfg.modelo, contents=conteudo, config=config)
                if not resp.text:
                    raise ValueError("resposta vazia")
                return interpretar_resposta(resp.text)
            except errors.APIError as e:
                if e.code not in CODIGOS_COM_NOVA_TENTATIVA:
                    raise ErroIA(f"{nome}: erro da API ({e.code}): {e.message}") from e
                ultimo_erro = e
            except ValueError as e:  # inclui json.JSONDecodeError
                ultimo_erro = e

            if tentativa < cfg.max_tentativas:
                espera = cfg.espera_base * 2 ** (tentativa - 1)
                log.warning("%s: tentativa %d/%d falhou (%s); nova tentativa em %.0fs",
                            nome, tentativa, cfg.max_tentativas, ultimo_erro, espera)
                self._dormir(espera)
        raise ErroIA(f"{nome}: sem resposta válida após {cfg.max_tentativas} tentativas "
                     f"({ultimo_erro})")
