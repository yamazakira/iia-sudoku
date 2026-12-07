from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from model.board import Grade, Tabuleiro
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
    iteracoes: int = 0
    avaliados: int = 0
    reinicios: int = 0
    custo_final: int | None = None
    resumo_agente: dict[str, Any] = field(default_factory=dict)
    serie_preenchidas: list[int] = field(default_factory=list)
    serie_desfeitas: list[int] = field(default_factory=list)
    serie_custo: list[int] = field(default_factory=list)
    serie_custo_medio: list[float] = field(default_factory=list)
    serie_custo_pior: list[int] = field(default_factory=list)
    serie_diversidade: list[float] = field(default_factory=list)
    passos_escape: list[tuple[int, str]] = field(default_factory=list)
    tentativas_por_celula: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=int))
    desfeitas_por_celula: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=int))
    conflitos_por_celula: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=int))
    fixas_iniciais: np.ndarray = field(default_factory=lambda: np.zeros((9, 9), dtype=bool))
    grade_anterior: Grade | None = None

    @classmethod
    def para(cls, agente: str, grade: Grade, dificuldade: str, parametros: dict[str, Any]) -> Metricas:
        # Cria as métricas de uma execução a partir da grade inicial
        matriz = np.array(grade)
        fixas = matriz != 0
        preenchidas = int(np.count_nonzero(fixas))
        return cls(
            agente=agente,
            dificuldade=dificuldade,
            parametros=dict(parametros),
            preenchidas_iniciais=preenchidas,
            serie_preenchidas=[preenchidas],
            serie_desfeitas=[0],
            fixas_iniciais=fixas,
        )

    @property
    def eh_busca_local(self) -> bool:
        return bool(self.serie_custo)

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
            dados = evento.dados
            if dados:
                self.iteracoes = int(dados.get("iteracao", max(0, len(self.serie_custo) - 1)))
                self.avaliados = int(dados.get("avaliados", self.avaliados))
                self.reinicios = int(dados.get("reinicios", self.reinicios))
                if "custo_medio" in dados:
                    self.serie_custo_medio.append(float(dados["custo_medio"]))
                if "custo_pior" in dados:
                    self.serie_custo_pior.append(int(dados["custo_pior"]))
                if "diversidade" in dados:
                    self.serie_diversidade.append(float(dados["diversidade"]))
                especial = dados.get("evento_especial", "")
                if especial in ("perturbação", "reinício", "expurgo"):
                    self.passos_escape.append((max(0, len(self.serie_custo) - 1), str(especial)))
            if self.grade_anterior is not None:
                for l in range(9):
                    for c in range(9):
                        if not self.fixas_iniciais[l, c] and self.grade_anterior[l][c] != evento.grade[l][c]:
                            self.tentativas_por_celula[l, c] += 1
                            self.tentativas += 1
            self.grade_anterior = [linha[:] for linha in evento.grade]
            for l, c in Tabuleiro(evento.grade).posicoes_em_conflito():
                self.conflitos_por_celula[l, c] += 1
            self._registrar(int(np.count_nonzero(np.array(evento.grade))))
        elif isinstance(evento, Finalizado):
            self.finalizado = True
            self.sucesso = evento.sucesso
            self.resumo_agente = dict(evento.resumo)
            for campo in ("iteracoes", "avaliados", "reinicios"):
                if campo in evento.resumo:
                    setattr(self, campo, int(evento.resumo[campo]))
            if "custo_final" in evento.resumo and evento.resumo["custo_final"] is not None:
                self.custo_final = int(evento.resumo["custo_final"])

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
        esforco = self.avaliados if self.eh_busca_local else self.tentativas
        return {
            "agente": self.agente,
            "dificuldade": self.dificuldade,
            "sucesso": self.sucesso,
            "timeout": timeout,
            "custo_final": 0 if self.sucesso else self.custo_final,
            "iteracoes": self.iteracoes if self.eh_busca_local else None,
            "avaliados": esforco,
            "reinicios": self.reinicios if self.eh_busca_local else None,
            "tentativas": esforco,
            "deducoes": self.deducoes if not self.eh_busca_local else None,
            "retrocessos": self.resumo_agente.get("retrocessos"),
            "celulas_desfeitas": self.desfeitas if not self.eh_busca_local else None,
            "profundidade_max": self.resumo_agente.get("profundidade_max"),
            "tempo_real_s": round(tempo_real_s, 3),
            "tempo_agente_s": round(tempo_agente_s, 4),
            "parametros": ", ".join(f"{k}={v}" for k, v in self.parametros.items()),
        }
