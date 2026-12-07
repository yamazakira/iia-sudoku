from __future__ import annotations

from collections import deque
from typing import Any, Iterator

from agents.base import Agente
from agents.shared import (
    EstadoLocal,
    MapaBlocos,
    diversidade_populacao,
    iterar_selecao,
    parametros_selecao,
    perturbar_estado,
)
from model.board import Grade, Tabuleiro
from model.events import Evento, Finalizado, Log, SubstituirGrade
from model.params import Parametro

_PARAMS_SELECAO = {p.nome: p for p in parametros_selecao()}


class BuscaEmFeixe(Agente):
    NOME = "Busca em Feixe"
    DESCRICAO = (
        "Busca local em feixe mantendo k estados paralelos, com seleção determinística, "
        "roleta, torneio, ranking ou Boltzmann."
    )
    PARAMETROS = [
        Parametro(
            "largura_feixe",
            "Largura do feixe (k)",
            "int",
            10,
            1,
            200,
            ajuda="Quantidade de estados mantidos simultaneamente no feixe em cada iteração.",
        ),
        _PARAMS_SELECAO["metodo_selecao"],
        Parametro(
            "vizinhanca",
            "Vizinhança",
            "escolha",
            "conflitos_bloco",
            opcoes=("conflitos_bloco", "todos_bloco"),
            ajuda="Troca pares de células não-fixas dentro do mesmo bloco 3x3.",
        ),
        _PARAMS_SELECAO["elitismo"],
        _PARAMS_SELECAO["tamanho_torneio"],
        _PARAMS_SELECAO["temperatura"],
        Parametro(
            "acao_estagnacao",
            "Ação ao estagnar",
            "escolha",
            "perturbar",
            opcoes=("perturbar", "reiniciar", "nenhuma"),
            ajuda="Estratégia aplicada quando o menor conflito do feixe não melhora por N iterações.",
        ),
        Parametro(
            "max_sem_melhora",
            "Máx. sem melhora",
            "int",
            40,
            1,
            5_000,
            ajuda="Iterações consecutivas sem reduzir o melhor custo antes de acionar a ação de estagnação.",
            ativo_quando={"acao_estagnacao": ("perturbar", "reiniciar")},
        ),
        Parametro(
            "max_iteracoes",
            "Máx. de iterações",
            "int",
            5_000,
            1,
            500_000,
            ajuda="Limite máximo de iterações (gerações) da busca em feixe.",
        ),
        Parametro(
            "semente",
            "Semente (-1 = aleatória)",
            "int",
            -1,
            -1,
            10**9,
            ajuda="Semente do gerador pseudoaleatório para reprodutibilidade.",
        ),
    ]

    def __init__(self, tabuleiro: Tabuleiro, **params: Any):
        if "metodo_selecao" not in params and "variante" in params:
            variante = params["variante"]
            params["metodo_selecao"] = "boltzmann" if variante == "estocastica" else variante
        super().__init__(tabuleiro, **params)
        self.iteracoes = 0
        self.avaliados = 0
        self.reinicios = 0
        self.melhor_custo_global: int | None = None
        self.melhor_grade_global: Grade = [linha[:] for linha in self.tab.grade]
        self.mapa = MapaBlocos.de_tabuleiro(self.tab)

    def resolver(self) -> Iterator[Evento]:
        k = int(self.params["largura_feixe"])
        metodo = str(self.params["metodo_selecao"])
        vizinhanca = str(self.params["vizinhanca"])
        acao_estagnacao = str(self.params["acao_estagnacao"])
        max_sem_melhora = int(self.params["max_sem_melhora"])
        max_iteracoes = int(self.params["max_iteracoes"])

        yield Log(
            f"Busca em Feixe iniciada: k={k}, seleção={metodo}, "
            f"vizinhança={vizinhanca}, estagnação={acao_estagnacao}"
        )

        if self.tab.conflitos() > 0:
            yield Log("O tabuleiro inicial possui conflitos nas pistas fixas.", "erro")
            yield Finalizado(False, [linha[:] for linha in self.tab.grade], self._resumo(False))
            return

        if not self.mapa.posicoes_livres:
            self.melhor_custo_global = 0
            yield Log("O sudoku já está completo e sem conflitos.", "sucesso")
            yield Finalizado(True, [linha[:] for linha in self.tab.grade], self._resumo(True))
            return

        feixe = self._inicializar_feixe(k)
        self._atualizar_melhor_global(feixe[0])
        melhor_ciclo = feixe[0]
        sem_melhora = 0

        capacidade_memoria = max(32, k * 25)
        fila_visitados: deque[tuple[int, ...]] = deque(maxlen=capacidade_memoria)
        conjunto_visitados: set[tuple[int, ...]] = set()
        self._registrar_visitados(feixe, fila_visitados, conjunto_visitados)

        yield self._evento_grade(feixe, iteracao=0, evento_especial="inicial")
        if feixe[0].custo == 0:
            yield Log("Solução encontrada já na inicialização do feixe!", "sucesso")
            yield Finalizado(True, [linha[:] for linha in feixe[0].grade], self._resumo(True))
            return

        for it in range(1, max_iteracoes + 1):
            self.iteracoes = it
            novo_feixe = self._expandir_e_selecionar(feixe, k, conjunto_visitados)
            if not novo_feixe:
                break

            feixe = novo_feixe
            self._atualizar_melhor_global(feixe[0])

            if feixe[0].custo == 0:
                yield self._evento_grade(feixe, iteracao=it)
                yield Log(
                    f"Solução encontrada na iteração {it} ({self.avaliados} vizinhos avaliados).",
                    "sucesso",
                )
                yield Finalizado(True, [linha[:] for linha in feixe[0].grade], self._resumo(True))
                return

            if feixe[0].custo < melhor_ciclo.custo:
                melhor_ciclo = feixe[0]
                sem_melhora = 0
            else:
                sem_melhora += 1

            evento_especial = ""
            if acao_estagnacao != "nenhuma" and sem_melhora >= max_sem_melhora:
                self.reinicios += 1
                sem_melhora = 0
                fila_visitados.clear()
                conjunto_visitados.clear()
                if acao_estagnacao == "reiniciar":
                    feixe = self._inicializar_feixe(k)
                    evento_especial = "reinício"
                else:
                    feixe = self._perturbar_feixe(melhor_ciclo, feixe, k)
                    evento_especial = "perturbação"
                melhor_ciclo = feixe[0]
                self._atualizar_melhor_global(feixe[0])

            self._registrar_visitados(feixe, fila_visitados, conjunto_visitados)
            yield self._evento_grade(feixe, iteracao=it, evento_especial=evento_especial)

            if feixe[0].custo == 0:
                yield Log(
                    f"Solução encontrada na iteração {it} após {evento_especial}.",
                    "sucesso",
                )
                yield Finalizado(True, [linha[:] for linha in feixe[0].grade], self._resumo(True))
                return

        yield Log(
            f"Limite de {self.iteracoes} iterações atingido (menor conflito obtido: {self.melhor_custo_global}).",
            "aviso",
        )
        yield Finalizado(False, [linha[:] for linha in self.melhor_grade_global], self._resumo(False))

    def _inicializar_feixe(self, k: int) -> list[EstadoLocal]:
        feixe: list[EstadoLocal] = []
        vistos: set[tuple[int, ...]] = set()
        tentativas_max = k * 8
        tentativas = 0
        while len(feixe) < k and tentativas < tentativas_max:
            tentativas += 1
            estado = EstadoLocal.aleatorio(self.tab, self.mapa, self.rng)
            if estado.assinatura not in vistos or tentativas >= k * 4:
                vistos.add(estado.assinatura)
                feixe.append(estado)
                if estado.custo == 0:
                    break
        feixe.sort(key=lambda e: e.custo)
        return feixe

    def _expandir_e_selecionar(
        self,
        feixe: list[EstadoLocal],
        k: int,
        visitados_recentes: set[tuple[int, ...]],
    ) -> list[EstadoLocal]:
        focar_conflitos = self.params["vizinhanca"] == "conflitos_bloco"
        candidatos: list[tuple[int, int, int, int, int, int]] = []
        pares_por_bloco = self.mapa.pares_por_bloco

        for idx_estado, estado in enumerate(feixe):
            gerados_estado = 0
            for pares in pares_por_bloco:
                for (l1, c1), (l2, c2) in pares:
                    if focar_conflitos and not (
                        estado.celula_em_conflito(l1, c1) or estado.celula_em_conflito(l2, c2)
                    ):
                        continue
                    custo_novo = estado.custo + estado.delta_troca(l1, c1, l2, c2)
                    candidatos.append((custo_novo, idx_estado, l1, c1, l2, c2))
                    gerados_estado += 1

            if gerados_estado == 0 and focar_conflitos:
                for pares in pares_por_bloco:
                    for (l1, c1), (l2, c2) in pares:
                        custo_novo = estado.custo + estado.delta_troca(l1, c1, l2, c2)
                        candidatos.append((custo_novo, idx_estado, l1, c1, l2, c2))

        if not candidatos:
            return []

        self.avaliados += len(candidatos)

        melhor_cand = min(candidatos, key=lambda item: item[0])
        if melhor_cand[0] == 0:
            _, idx_estado, l1, c1, l2, c2 = melhor_cand
            vencedor = feixe[idx_estado].aplicar_troca(l1, c1, l2, c2, 0, self.mapa.indice_pos)
            return [vencedor] + feixe[: max(0, k - 1)]

        fluxo = iterar_selecao(
            candidatos,
            self.rng,
            metodo=str(self.params["metodo_selecao"]),
            chave_custo=lambda item: item[0],
            elitismo=bool(self.params["elitismo"]),
            qtd_elite=1,
            tamanho_torneio=int(self.params["tamanho_torneio"]),
            temperatura=float(self.params["temperatura"]),
        )

        selecionados: list[EstadoLocal] = []
        reserva_visitados: list[EstadoLocal] = []
        assinaturas_escolhidas: set[tuple[int, ...]] = set()
        indice_pos = self.mapa.indice_pos

        for custo_novo, idx_estado, l1, c1, l2, c2 in fluxo:
            novo_estado = feixe[idx_estado].aplicar_troca(l1, c1, l2, c2, custo_novo, indice_pos)
            ass = novo_estado.assinatura
            if ass in assinaturas_escolhidas:
                continue
            assinaturas_escolhidas.add(ass)
            if ass in visitados_recentes:
                if len(reserva_visitados) < k:
                    reserva_visitados.append(novo_estado)
                continue
            selecionados.append(novo_estado)
            if len(selecionados) >= k:
                break

        if len(selecionados) < k:
            selecionados.extend(reserva_visitados[: k - len(selecionados)])

        selecionados.sort(key=lambda e: e.custo)
        return selecionados

    def _perturbar_feixe(
        self,
        melhor_ciclo: EstadoLocal,
        feixe_atual: list[EstadoLocal],
        k: int,
    ) -> list[EstadoLocal]:
        if not self.mapa.blocos_com_pares:
            return feixe_atual

        novos: list[EstadoLocal] = []
        vistos: set[tuple[int, ...]] = set()
        fontes = [melhor_ciclo] + feixe_atual
        qtd_aleatorios = 1 if k >= 4 else 0
        alvo_perturbados = k - qtd_aleatorios

        tentativas = 0
        while len(novos) < alvo_perturbados and tentativas < k * 6:
            base = fontes[tentativas % len(fontes)]
            tentativas += 1
            atual = perturbar_estado(base, self.mapa, self.rng, min_trocas=2, max_trocas=4, focar_conflitos=True)
            if atual.assinatura not in vistos or tentativas >= k * 3:
                vistos.add(atual.assinatura)
                novos.append(atual)

        while len(novos) < k:
            novos.append(EstadoLocal.aleatorio(self.tab, self.mapa, self.rng))

        novos.sort(key=lambda e: e.custo)
        return novos

    @staticmethod
    def _registrar_visitados(
        feixe: list[EstadoLocal],
        fila: deque[tuple[int, ...]],
        conjunto: set[tuple[int, ...]],
    ) -> None:
        for estado in feixe:
            ass = estado.assinatura
            if ass in conjunto:
                continue
            if fila.maxlen and len(fila) >= fila.maxlen:
                antigo = fila.popleft()
                conjunto.discard(antigo)
            fila.append(ass)
            conjunto.add(ass)

    def _atualizar_melhor_global(self, candidato: EstadoLocal) -> None:
        if self.melhor_custo_global is None or candidato.custo < self.melhor_custo_global:
            self.melhor_custo_global = candidato.custo
            self.melhor_grade_global = [linha[:] for linha in candidato.grade]

    def _evento_grade(
        self,
        feixe: list[EstadoLocal],
        iteracao: int,
        evento_especial: str = "",
    ) -> SubstituirGrade:
        custos = [e.custo for e in feixe]
        melhor = feixe[0]
        custo_medio = round(sum(custos) / len(custos), 2)
        custo_pior = custos[-1]
        diversidade = diversidade_populacao(feixe, len(self.mapa.posicoes_livres))

        if iteracao == 0:
            rotulo = f"Feixe inicial (k={len(feixe)})"
        else:
            extra = f" · {evento_especial}" if evento_especial else ""
            rotulo = f"Iteração {iteracao}{extra} · média={custo_medio:.1f}"

        dados = {
            "iteracao": iteracao,
            "largura_feixe": len(feixe),
            "custo_melhor": melhor.custo,
            "custo_medio": custo_medio,
            "custo_pior": custo_pior,
            "diversidade": diversidade,
            "avaliados": self.avaliados,
            "reinicios": self.reinicios,
            "custos_feixe": custos[:20],
            "evento_especial": evento_especial,
        }
        return SubstituirGrade([linha[:] for linha in melhor.grade], rotulo=rotulo, custo=melhor.custo, dados=dados)

    def _resumo(self, sucesso: bool) -> dict[str, Any]:
        return {
            "iteracoes": self.iteracoes,
            "avaliados": self.avaliados,
            "reinicios": self.reinicios,
            "custo_final": 0 if sucesso else self.melhor_custo_global,
        }
