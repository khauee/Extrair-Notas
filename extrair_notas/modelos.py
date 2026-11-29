from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class Nota:
    """Uma nota fiscal já interpretada.

    Campo ``None`` significa "não encontrado". Nada é preenchido com chute:
    o que está duvidoso vira um texto em ``avisos`` e a nota vai para revisão.
    """

    arquivo: str
    favorecido: str | None = None
    especificacao: str | None = None
    secretaria: str | None = None
    licitacao: str | None = None  # "SIM" | "NAO"
    valor: Decimal | None = None
    data_emissao: date | None = None
    chave_acesso: str | None = None
    avisos: list[str] = field(default_factory=list)

    @property
    def precisa_revisao(self) -> bool:
        return bool(self.avisos)


@dataclass
class ResultadoLote:
    notas: list[Nota] = field(default_factory=list)
    falhas: list[tuple[str, str]] = field(default_factory=list)  # (arquivo, motivo)

    @property
    def para_revisar(self) -> list[Nota]:
        return [n for n in self.notas if n.precisa_revisao]
