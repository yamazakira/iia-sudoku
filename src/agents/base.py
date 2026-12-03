from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import Any, Iterator

from model.board import Tabuleiro
from model.events import Evento
from model.params import Parametro


class Agente(ABC):
    NOME: str = "Agente"
    DESCRICAO: str = ""
    PARAMETROS: list[Parametro] = []

    def __init__(self, tabuleiro: Tabuleiro, **params: Any):
        self.tab = tabuleiro.copia()
        self.params = {p.nome: p.converter(params.get(p.nome, p.padrao)) for p in self.PARAMETROS}
        semente = self.params.get("semente", -1)
        self.rng = random.Random(None if semente in (None, -1) else semente)

    @classmethod
    def parametros_padrao(cls) -> dict[str, Any]:
        return {p.nome: p.padrao for p in cls.PARAMETROS}

    @abstractmethod
    def resolver(self) -> Iterator[Evento]:
        raise NotImplementedError
