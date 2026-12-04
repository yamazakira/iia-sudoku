from __future__ import annotations

import time
from typing import Callable, Iterator

from config import TIMEOUT_S
from model.events import Evento, Finalizado, Log

Observador = Callable[[Evento], None]


class Executor:
    def __init__(self, gerador: Iterator[Evento], timeout_s: float = TIMEOUT_S,
                 observadores: list[Observador] | None = None):
        # Guarda o gerador do agente e prepara os contadores da execução
        self.gerador = gerador
        self.timeout_s = timeout_s
        self.observadores = observadores or []
        self.tempo_agente = 0.0
        self.tempo_real_acumulado = 0.0
        self.inicio_cronometro: float | None = None
        self.passos = 0
        self.terminado = False
        self.estourou_tempo = False

    def _proximo(self) -> Evento | None:
        # Pede o próximo evento ao agente medindo apenas o tempo gasto dentro dele
        inicio = time.perf_counter()
        try:
            return next(self.gerador)
        except StopIteration:
            self.terminado = True
            return None
        finally:
            self.tempo_agente += time.perf_counter() - inicio

    def _notificar(self, evento: Evento) -> None:
        # Repassa o evento para todos os observadores registrados
        for observador in self.observadores:
            observador(evento)

    def iniciar_cronometro(self) -> None:
        # Começa a contar o tempo real (relógio de parede) da execução contínua
        if self.inicio_cronometro is None and not self.terminado:
            self.inicio_cronometro = time.perf_counter()

    def pausar_cronometro(self) -> None:
        # Para a contagem de tempo real, guardando o tempo já decorrido
        if self.inicio_cronometro is not None:
            self.tempo_real_acumulado += time.perf_counter() - self.inicio_cronometro
            self.inicio_cronometro = None

    @property
    def tempo_real(self) -> float:
        # Tempo real decorrido enquanto o agente esteve em execução, excluindo pausas
        if self.inicio_cronometro is None:
            return self.tempo_real_acumulado
        return self.tempo_real_acumulado + time.perf_counter() - self.inicio_cronometro

    def avancar(self, quantidade: int = 1) -> list[Evento]:
        # Avança até `quantidade` eventos e devolve os eventos produzidos
        avulso = self.inicio_cronometro is None
        if avulso:
            self.iniciar_cronometro()
        try:
            return self._avancar(quantidade)
        finally:
            if avulso or self.terminado:
                self.pausar_cronometro()

    def _avancar(self, quantidade: int) -> list[Evento]:
        # Puxa os eventos do agente, notifica os observadores e aplica o timeout
        eventos: list[Evento] = []
        while len(eventos) < quantidade and not self.terminado:
            evento = self._proximo()
            if evento is None:
                break
            self.passos += 1
            self._notificar(evento)
            eventos.append(evento)
            if isinstance(evento, Finalizado):
                self.terminado = True
            elif self.tempo_agente > self.timeout_s:
                eventos.extend(self._encerrar_por_timeout())
        return eventos

    def _encerrar_por_timeout(self) -> list[Evento]:
        # Interrompe o agente e gera os eventos de término por tempo esgotado
        self.gerador.close()
        self.terminado = True
        self.estourou_tempo = True
        extras = [Log(f"Tempo limite de {self.timeout_s:.0f}s atingido.", "erro"),
                  Finalizado(False, [], {"timeout": True})]
        for evento in extras:
            self._notificar(evento)
        return extras

    def rodar_ate_fim(self) -> list[Evento]:
        # Executa o agente até terminar, sem pausas
        eventos: list[Evento] = []
        self.iniciar_cronometro()
        while not self.terminado:
            eventos.extend(self._avancar(10_000))
        self.pausar_cronometro()
        return eventos

    def cancelar(self) -> None:
        # Encerra o gerador do agente sem produzir eventos
        self.pausar_cronometro()
        self.gerador.close()
        self.terminado = True
