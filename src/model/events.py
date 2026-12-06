from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from model.board import Grade


@dataclass(frozen=True)
class Evento:
    pass


@dataclass(frozen=True)
class Atribuir(Evento):
    linha: int
    coluna: int
    valor: int
    tipo: str = "tentativa"


@dataclass(frozen=True)
class Remover(Evento):
    linha: int
    coluna: int


@dataclass(frozen=True)
class SubstituirGrade(Evento):
    grade: Grade
    rotulo: str = ""
    custo: int | None = None
    dados: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Log(Evento):
    mensagem: str
    nivel: str = "info"


@dataclass(frozen=True)
class Estatisticas(Evento):
    dados: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Finalizado(Evento):
    sucesso: bool
    grade: Grade
    resumo: dict[str, Any] = field(default_factory=dict)
