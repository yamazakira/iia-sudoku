from __future__ import annotations

import time
from typing import Iterator

from agents.base import Agente
from model.board import Posicao, Tabuleiro
from model.events import Atribuir, Estatisticas, Evento, Finalizado, Log, Remover
from model.params import Parametro


class Backtracking(Agente):
    NOME = "Backtracking"
    DESCRICAO = "Busca em profundidade com retrocesso e heurísticas de poda ajustáveis."
    PARAMETROS = [
        Parametro("escolha_celula", "Escolha da célula", "escolha", "mrv",
                  opcoes=("primeira", "mrv")),
        Parametro("ordem_valores", "Ordem dos valores", "escolha", "crescente",
                  opcoes=("crescente", "aleatoria", "menos_restritivo")),
        Parametro("verificacao_antecipada", "Verificação antecipada", "bool", True),
        Parametro("propagacao_unitaria", "Propagação unitária", "bool", True),
        Parametro("valor_unico", "Valor único na unidade", "bool", False),
        Parametro("max_passos", "Máx. de tentativas", "int", 1_000_000, 1, 100_000_000),
        Parametro("intervalo_estatisticas", "Intervalo de estatísticas", "int", 100, 1, 100_000),
        Parametro("semente", "Semente (-1 = aleatória)", "int", -1, -1, 10**9),
    ]

    UNIDADES: list[list[Posicao]] = (
        [[(l, c) for c in range(9)] for l in range(9)]
        + [[(l, c) for l in range(9)] for c in range(9)]
        + [[(bl + i, bc + j) for i in range(3) for j in range(3)] for bl in (0, 3, 6) for bc in (0, 3, 6)]
    )

    def __init__(self, tabuleiro: Tabuleiro, **params):
        super().__init__(tabuleiro, **params)
        self.tentativas = 0
        self.deducoes = 0
        self.retrocessos = 0
        self.profundidade_max = 0
        self.limite_atingido = False

    def resolver(self) -> Iterator[Evento]:
        inicio = time.perf_counter()
        ativos = [n for n in ("verificacao_antecipada", "propagacao_unitaria", "valor_unico") if self.params[n]]
        yield Log(f"Backtracking iniciado: célula={self.params['escolha_celula']}, "
                  f"valores={self.params['ordem_valores']}, poda={ativos or 'nenhuma'}")
        yield Log(f"{len(self.tab.vazias())} células vazias")

        sucesso = False
        if self.tab.conflitos():
            yield Log("O tabuleiro inicial possui conflitos.", "erro")
        else:
            deduzidas: list[Posicao] = []
            if (yield from self._propagar(deduzidas)):
                sucesso = yield from self._buscar(0)

        resumo = {
            "tentativas": self.tentativas,
            "deducoes": self.deducoes,
            "retrocessos": self.retrocessos,
            "profundidade_max": self.profundidade_max,
            "tempo_s": round(time.perf_counter() - inicio, 4),
        }
        if sucesso:
            yield Log("Solução encontrada.", "sucesso")
        elif self.limite_atingido:
            yield Log("Limite de tentativas atingido.", "aviso")
        else:
            yield Log("O sudoku não possui solução.", "erro")
        yield Finalizado(sucesso, [linha[:] for linha in self.tab.grade], resumo)

    def _buscar(self, profundidade: int) -> Iterator[Evento]:
        self.profundidade_max = max(self.profundidade_max, profundidade)
        celula = self._escolher_celula()
        if celula is None:
            return True
        l, c = celula
        for v in self._ordenar_valores(l, c):
            if self.tentativas >= self.params["max_passos"]:
                self.limite_atingido = True
                return False
            self.tentativas += 1
            self.tab.atribuir(l, c, v)
            yield Atribuir(l, c, v, "tentativa")

            deduzidas: list[Posicao] = []
            if (yield from self._propagar(deduzidas)) and (yield from self._buscar(profundidade + 1)):
                return True
            if self.limite_atingido:
                return False

            for i, j in reversed([(l, c)] + deduzidas):
                self.tab.limpar(i, j)
                yield Remover(i, j)
            self.retrocessos += 1
            if self.retrocessos % self.params["intervalo_estatisticas"] == 0:
                yield self._estatisticas(profundidade)
        return False

    def _propagar(self, deduzidas: list[Posicao]) -> Iterator[Evento]:
        verificar = self.params["verificacao_antecipada"]
        unitaria = self.params["propagacao_unitaria"]
        unico = self.params["valor_unico"]
        if not (verificar or unitaria or unico):
            return True

        while True:
            dominios = {p: self.tab.candidatos(*p) for p in self.tab.vazias()}
            if verificar and any(not d for d in dominios.values()):
                return False

            forcada = None
            if unitaria:
                forcada = next(((p, next(iter(d))) for p, d in dominios.items() if len(d) == 1), None)
            if forcada is None and unico:
                forcada = self._valor_unico(dominios)
                if forcada is False:
                    return False
            if forcada is None:
                return True

            (l, c), v = forcada
            if not self.tab.pode_atribuir(l, c, v):
                return False
            self.tab.atribuir(l, c, v)
            deduzidas.append((l, c))
            self.deducoes += 1
            yield Atribuir(l, c, v, "dedução")

    def _valor_unico(self, dominios: dict[Posicao, set[int]]):
        for unidade in self.UNIDADES:
            presentes = {self.tab.valor(l, c) for l, c in unidade}
            for v in range(1, 10):
                if v in presentes:
                    continue
                possiveis = [p for p in unidade if p in dominios and v in dominios[p]]
                if not possiveis:
                    return False if self.params["verificacao_antecipada"] else None
                if len(possiveis) == 1:
                    return possiveis[0], v
        return None

    def _escolher_celula(self) -> Posicao | None:
        vazias = self.tab.vazias()
        if not vazias:
            return None
        if self.params["escolha_celula"] == "mrv":
            return min(vazias, key=lambda p: len(self.tab.candidatos(*p)))
        return vazias[0]

    def _ordenar_valores(self, l: int, c: int) -> list[int]:
        valores = sorted(self.tab.candidatos(l, c))
        modo = self.params["ordem_valores"]
        if modo == "aleatoria":
            self.rng.shuffle(valores)
        elif modo == "menos_restritivo":
            vizinhas = [p for p in self.tab.vizinhos(l, c) if self.tab.valor(*p) == 0]
            valores.sort(key=lambda v: sum(v in self.tab.candidatos(*p) for p in vizinhas))
        return valores

    def _estatisticas(self, profundidade: int) -> Estatisticas:
        return Estatisticas({
            "tentativas": self.tentativas,
            "deducoes": self.deducoes,
            "retrocessos": self.retrocessos,
            "profundidade": profundidade,
            "vazias": len(self.tab.vazias()),
        })
