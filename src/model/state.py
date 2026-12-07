from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from config import INTERVALO_PADRAO_S, PASSOS_POR_ATUALIZACAO_PADRAO
from model.board import Grade, Posicao, Tabuleiro


@dataclass
class LinhaLog:
    mensagem: str
    nivel: str = "info"


@dataclass
class EstadoApp:
    STATUS_PARADO = "parado"
    STATUS_RODANDO = "rodando"
    STATUS_PAUSADO = "pausado"
    STATUS_CONCLUIDO = "concluido"

    tabuleiro_original: Tabuleiro = field(default_factory=Tabuleiro.vazio)
    solucao_conhecida: Grade | None = None
    dificuldade: str = ""

    grade_exibida: Grade = field(default_factory=lambda: Tabuleiro.vazio().grade)
    destaques: dict[Posicao, str] = field(default_factory=dict)
    rotulo_grade: str = ""
    custo_atual: int | None = None
    celula_selecionada: Posicao | None = None

    algoritmo_selecionado: str = ""
    valores_parametros: dict[str, dict[str, Any]] = field(default_factory=dict)

    status: str = STATUS_PARADO
    velocidade_idx: int = 0
    intervalo_s: float = INTERVALO_PADRAO_S
    passos_atualizacao: int = PASSOS_POR_ATUALIZACAO_PADRAO
    passos_clique: int = 1

    logs: list[LinhaLog] = field(default_factory=list)
    trace: list[LinhaLog] = field(default_factory=list)
    estatisticas: dict[str, Any] = field(default_factory=dict)
    resumo_final: dict[str, Any] = field(default_factory=dict)

    def carregar(self, tabuleiro: Tabuleiro, solucao: Grade | None = None, dificuldade: str = "") -> None:
        self.tabuleiro_original = tabuleiro.copia()
        self.solucao_conhecida = [linha[:] for linha in solucao] if solucao else None
        self.dificuldade = dificuldade
        self.reiniciar_exibicao()

    def reiniciar_exibicao(self) -> None:
        self.grade_exibida = [linha[:] for linha in self.tabuleiro_original.grade]
        self.destaques.clear()
        self.rotulo_grade = ""
        self.custo_atual = None
        self.estatisticas.clear()
        self.resumo_final.clear()
        self.trace.clear()
        self.status = self.STATUS_PARADO

    def adicionar_log(self, mensagem: str, nivel: str = "info", limite: int = 500) -> None:
        self.logs.append(LinhaLog(mensagem, nivel))
        del self.logs[:-limite]

    def adicionar_trace(self, mensagem: str, nivel: str = "info", limite: int = 2000) -> None:
        self.trace.append(LinhaLog(mensagem, nivel))
        if len(self.trace) > limite * 1.5:
            del self.trace[:-limite]

    @property
    def em_execucao(self) -> bool:
        return self.status in (self.STATUS_RODANDO, self.STATUS_PAUSADO)

    @property
    def editavel(self) -> bool:
        return self.status in (self.STATUS_PARADO, self.STATUS_CONCLUIDO)
