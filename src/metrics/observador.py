from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from model.board import Grade
from model.events import Atribuir, Evento, Finalizado, Remover, SubstituirGrade


@dataclass
class Metricas:
    agente: str = ""
    dificuldade: str = ""
    parametros: dict[str, Any] = field(default_factory=dict)
    preenchidas_iniciais: int = 0
    sucesso: bool = False
    finalizado: bool = False
    tentativas: int = 0
    deducoes: int = 0
    custo_final: int | None = None
    resumo_agente: dict[str, Any] = field(default_factory=dict)
    serie_preenchidas: list[int] = field(default_factory=list)
    serie_desfeitas: list[int] = field(default_factory=list)
    serie_custo: list[int] = field(default_factory=list)
    tentativas_por_celula: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=int))
    desfeitas_por_celula: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=int))

    @classmethod
    def para(cls, agente: str, grade: Grade, dificuldade: str, parametros: dict[str, Any]) -> Metricas:
        # Cria as métricas de uma execução a partir da grade inicial
        preenchidas = int(np.count_nonzero(np.array(grade)))
        return cls(agente=agente, dificuldade=dificuldade, parametros=dict(parametros),
                   preenchidas_iniciais=preenchidas, serie_preenchidas=[preenchidas], serie_desfeitas=[0])

    def __call__(self, evento: Evento) -> None:
        # Atualiza as métricas de acordo com o evento recebido do agente
        atual = self.serie_preenchidas[-1]
        if isinstance(evento, Atribuir):
            if evento.tipo == "dedução":
                self.deducoes += 1
            else:
                self.tentativas += 1
                self.tentativas_por_celula[evento.linha, evento.coluna] += 1
            self._registrar(atual + 1)
        elif isinstance(evento, Remover):
            self.desfeitas_por_celula[evento.linha, evento.coluna] += 1
            self._registrar(atual - 1)
        elif isinstance(evento, SubstituirGrade):
            if evento.custo is not None:
                self.serie_custo.append(evento.custo)
                self.custo_final = evento.custo
            self._registrar(int(np.count_nonzero(np.array(evento.grade))))
        elif isinstance(evento, Finalizado):
            self.finalizado = True
            self.sucesso = evento.sucesso
            self.resumo_agente = dict(evento.resumo)

    def _registrar(self, preenchidas: int) -> None:
        # Acrescenta um ponto nas séries de células preenchidas e desfeitas
        self.serie_preenchidas.append(preenchidas)
        self.serie_desfeitas.append(self.desfeitas)

    @property
    def desfeitas(self) -> int:
        # Total de células apagadas por retrocesso durante a busca
        return int(self.desfeitas_por_celula.sum())

    def linha_historico(self, tempo_real_s: float, tempo_agente_s: float, timeout: bool) -> dict[str, Any]:
        # Resume a execução em um dicionário pronto para virar linha de tabela
        return {
            "agente": self.agente,
            "dificuldade": self.dificuldade,
            "sucesso": self.sucesso,
            "timeout": timeout,
            "tentativas": self.tentativas,
            "deducoes": self.deducoes,
            "retrocessos": self.resumo_agente.get("retrocessos"),
            "celulas_desfeitas": self.desfeitas,
            "profundidade_max": self.resumo_agente.get("profundidade_max"),
            "tempo_real_s": round(tempo_real_s, 3),
            "tempo_agente_s": round(tempo_agente_s, 4),
            "parametros": ", ".join(f"{k}={v}" for k, v in self.parametros.items()),
        }
