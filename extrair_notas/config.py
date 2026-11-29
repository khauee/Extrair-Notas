"""Configuração lida de variáveis de ambiente (e de um .env, se existir)."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _carregar_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:  # python-dotenv é opcional
        return
    load_dotenv()


@dataclass(frozen=True)
class Config:
    projeto: str | None = None
    localizacao: str = "global"
    modelo: str = "gemini-3.1-flash-lite"
    orgao: str = "uma prefeitura municipal"
    max_tentativas: int = 4
    espera_base: float = 2.0  # segundos; dobra a cada nova tentativa
    pausa_entre_arquivos: float = 0.0

    @property
    def ia_disponivel(self) -> bool:
        return bool(self.projeto)

    @classmethod
    def do_ambiente(cls) -> "Config":
        _carregar_dotenv()
        env = os.environ
        return cls(
            projeto=env.get("GOOGLE_CLOUD_PROJECT") or None,
            localizacao=env.get("GOOGLE_CLOUD_LOCATION", cls.localizacao),
            modelo=env.get("GEMINI_MODEL", cls.modelo),
            orgao=env.get("ORGAO_NOME", cls.orgao),
            max_tentativas=int(env.get("IA_MAX_TENTATIVAS", cls.max_tentativas)),
            espera_base=float(env.get("IA_ESPERA_BASE", cls.espera_base)),
            pausa_entre_arquivos=float(env.get("IA_PAUSA", cls.pausa_entre_arquivos)),
        )
