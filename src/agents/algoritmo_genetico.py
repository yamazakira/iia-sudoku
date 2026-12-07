from __future__ import annotations

from typing import Any, Iterator

from agents.base import Agente
from agents.shared import (
    EstadoLocal,
    MapaBlocos,
    cruzar_blocos,
    diversidade_populacao,
)
from model.board import Grade, Tabuleiro
from model.events import Evento, Finalizado, Log, SubstituirGrade
from model.params import Parametro


class AlgoritmoGenetico(Agente):
    NOME = "Algoritmo Genético"
    DESCRICAO = (
        "Sudoku-GA: algoritmo genético com representação por blocos 3x3, seleção por torneio K, "
        "cruzamento bloco a bloco, mutação de pares dentro do bloco, elitismo e operador de "
        "Expurgo (Purge) para escapar de ótimos locais (Gerges, Zouein & Azar, 2018)."
    )
    PARAMETROS = [
        Parametro("tamanho_populacao", "Tamanho da população (n)", "int", 400, 4, 5_000,
                  ajuda="Número de grades (cromossomos) mantidas em cada geração."),
        Parametro("tamanho_torneio", "Torneio (K)", "int", 7, 2, 100,
                  ajuda="Quantidade de indivíduos sorteados em cada torneio para selecionar um pai."),
        Parametro("taxa_mutacao_filho", "Mutação do filho (μ)", "float", 0.05, 0.0, 1.0,
                  ajuda="Probabilidade de mutar o filho gerado pelo cruzamento."),
        Parametro("taxa_mutacao_pais", "Mutação dos pais (μ')", "float", 0.50, 0.0, 1.0,
                  ajuda="Probabilidade de mutar cada pai antes de escolher o melhor deles."),
        Parametro("iteracoes_expurgo", "Gerações até expurgo (ρ)", "int", 200, 1, 5_000,
                  ajuda="Gerações sem alteração da função objetivo antes de acionar o Expurgo."),
        Parametro("max_iteracoes", "Máx. de iterações", "int", 3_000, 1, 1_000_000,
                  ajuda="Critério de parada pelo número máximo de gerações."),
        Parametro("semente", "Semente (-1 = aleatória)", "int", -1, -1, 10**9,
                  ajuda="Semente do gerador pseudoaleatório para reprodutibilidade."),
    ]

    def __init__(self, tabuleiro: Tabuleiro, **params: Any):
        super().__init__(tabuleiro, **params)
        self.iteracoes = 0
        self.avaliados = 0
        self.expurgos = 0
        self.melhor_custo_global: int | None = None
        self.melhor_grade_global: Grade = [linha[:] for linha in self.tab.grade]
        self.mapa = MapaBlocos.de_tabuleiro(self.tab)

    # ------------------------------------------------------------------ Figura 3

    def resolver(self) -> Iterator[Evento]:
        n = int(self.params["tamanho_populacao"])
        k = int(self.params["tamanho_torneio"])
        mu = float(self.params["taxa_mutacao_filho"])
        mu_prime = float(self.params["taxa_mutacao_pais"])
        gamma = int(self.params["iteracoes_expurgo"])
        max_iteracoes = int(self.params["max_iteracoes"])

        yield Log(
            f"Sudoku-GA iniciado: n={n}, K={k}, μ={mu}, μ'={mu_prime}, "
            f"expurgo(ρ)={gamma}, máx. gerações={max_iteracoes}"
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

        # População P = Inicializar População Aleatória (3.1.2)
        populacao = [EstadoLocal.aleatorio(self.tab, self.mapa, self.rng, penalidade_pares=True) for _ in range(n)]
        populacao.sort(key=lambda e: e.custo)
        self.avaliados += n

        melhor = populacao[0]
        self._atualizar_melhor_global(melhor)
        sem_melhora = 0

        yield self._evento_grade(populacao, iteracao=0, evento_especial="inicial")
        if melhor.custo == 0:
            yield Log("Solução encontrada já na população inicial!", "sucesso")
            yield Finalizado(True, [linha[:] for linha in melhor.grade], self._resumo(True))
            return

        # Enquanto Penalidade(Melhor) != 0 e iteração < iteração_máxima
        for it in range(1, max_iteracoes + 1):
            self.iteracoes = it

            # Elitismo (3.1.7): MELHOR_DE_G passa intacto para newG
            nova_geracao: list[EstadoLocal] = [melhor]

            # Enquanto |newG| < |G|
            while len(nova_geracao) < n:
                idx1 = self._torneio_k(populacao, k)
                idx2 = self._torneio_k(populacao, k, excluir_idx=idx1)  # G - {Pai1}
                pai1 = populacao[idx1]
                pai2 = populacao[idx2]

                filho = cruzar_blocos(pai1, pai2, self.mapa, self.rng, ponto_unico=False)
                filho = self._mutar(filho, mu)

                pai1_mut = self._mutar(pai1, mu_prime)
                pai2_mut = self._mutar(pai2, mu_prime)
                melhor_pai = pai1_mut if pai1_mut.custo <= pai2_mut.custo else pai2_mut

                self.avaliados += 3

                nova_geracao.append(melhor_pai)
                if len(nova_geracao) < n:
                    nova_geracao.append(filho)

            populacao = nova_geracao[:n]
            populacao.sort(key=lambda e: e.custo)

            if populacao[0].custo < melhor.custo:
                melhor = populacao[0]
                self._atualizar_melhor_global(melhor)
                sem_melhora = 0
            else:
                sem_melhora += 1

            if melhor.custo == 0:
                yield self._evento_grade(populacao, iteracao=it)
                yield Log(
                    f"Solução encontrada na geração {it} ({self.avaliados} avaliações contabilizadas).",
                    "sucesso",
                )
                yield Finalizado(True, [linha[:] for linha in melhor.grade], self._resumo(True))
                return

            # Purga (G) (3.1.8): quando a função objetivo não muda por γ iterações
            evento_especial = ""
            if sem_melhora >= gamma:
                self.expurgos += 1
                sem_melhora = 0
                populacao = self._aplicar_expurgo(populacao, melhor)
                populacao.sort(key=lambda e: e.custo)
                if populacao[0].custo < melhor.custo:
                    melhor = populacao[0]
                    self._atualizar_melhor_global(melhor)
                evento_especial = "expurgo"

            yield self._evento_grade(populacao, iteracao=it, evento_especial=evento_especial)

            if melhor.custo == 0:
                yield Log(f"Solução encontrada na geração {it} após expurgo.", "sucesso")
                yield Finalizado(True, [linha[:] for linha in melhor.grade], self._resumo(True))
                return

        yield Log(
            f"Limite de {self.iteracoes} gerações atingido (menor penalidade: {self.melhor_custo_global}).",
            "aviso",
        )
        yield Finalizado(False, [linha[:] for linha in self.melhor_grade_global], self._resumo(False))

    # ------------------------------------------------------------------ operadores

    def _torneio_k(
        self,
        populacao: list[EstadoLocal],
        k: int,
        excluir_idx: int | None = None,
    ) -> int:
        """
        Torneio K (3.1.4): sorteia K cromossomos e mantém o mais apto (menor penalidade).
        Com excluir_idx, sorteia de G - {Pai1} em O(K), sem montar a lista inteira.
        """
        n = len(populacao)
        if n <= 1:
            return 0
        universo = n - 1 if excluir_idx is not None else n
        candidatos = self.rng.sample(range(universo), min(k, universo))
        if excluir_idx is not None:
            candidatos = [i if i < excluir_idx else i + 1 for i in candidatos]
        return min(candidatos, key=lambda idx: populacao[idx].custo)

    def _mutar(self, estado: EstadoLocal, probabilidade: float) -> EstadoLocal:
        """
        Mutação (3.1.6): com a probabilidade dada, escolhe um bloco 3x3 ao acaso
        e troca dois pares de células não fixas dentro dele.
        """
        if not self.mapa.blocos_com_pares or self.rng.random() >= probabilidade:
            return estado

        bloco = self.rng.choice(self.mapa.blocos_com_pares)
        pares = self.mapa.pares_por_bloco[bloco]
        num_trocas = 2 if len(self.mapa.blocos_livres[bloco]) >= 4 else 1

        atual = estado
        for _ in range(num_trocas):
            (l1, c1), (l2, c2) = self.rng.choice(pares)
            novo_custo = atual.custo + atual.delta_troca(l1, c1, l2, c2)
            atual = atual.aplicar_troca(l1, c1, l2, c2, novo_custo, self.mapa.indice_pos)
        return atual

    def _aplicar_expurgo(
        self,
        populacao: list[EstadoLocal],
        melhor: EstadoLocal,
    ) -> list[EstadoLocal]:
        """
        Expurgo (3.1.8): cruza toda a população com o melhor cromossomo; o melhor,
        mutado ao final, também entra. Todos vão para a próxima geração.
        """
        nova_pop = [
            cruzar_blocos(ind, melhor, self.mapa, self.rng, ponto_unico=False)
            for ind in populacao
        ]
        nova_pop[-1] = self._mutar(melhor, 1.0)
        self.avaliados += len(nova_pop)
        return nova_pop

    # ------------------------------------------------------------------ utilidades

    def _atualizar_melhor_global(self, candidato: EstadoLocal) -> None:
        if self.melhor_custo_global is None or candidato.custo < self.melhor_custo_global:
            self.melhor_custo_global = candidato.custo
            self.melhor_grade_global = [linha[:] for linha in candidato.grade]

    def _evento_grade(
        self,
        populacao: list[EstadoLocal],
        iteracao: int,
        evento_especial: str = "",
    ) -> SubstituirGrade:
        custos = [e.custo for e in populacao]
        melhor = populacao[0]
        custo_medio = round(sum(custos) / len(custos), 2)
        custo_pior = custos[-1]
        diversidade = diversidade_populacao(populacao, len(self.mapa.posicoes_livres))

        if iteracao == 0:
            rotulo = f"População inicial (n={len(populacao)})"
        else:
            extra = f" · {evento_especial}" if evento_especial else ""
            rotulo = f"Geração {iteracao}{extra} · média={custo_medio:.1f}"

        dados = {
            "iteracao": iteracao,
            "largura_feixe": len(populacao),
            "custo_melhor": melhor.custo,
            "custo_medio": custo_medio,
            "custo_pior": custo_pior,
            "diversidade": diversidade,
            "avaliados": self.avaliados,
            "reinicios": self.expurgos,
            "custos_feixe": custos[:20],
            "evento_especial": evento_especial,
        }
        return SubstituirGrade([linha[:] for linha in melhor.grade], rotulo=rotulo, custo=melhor.custo, dados=dados)

    def _resumo(self, sucesso: bool) -> dict[str, Any]:
        return {
            "iteracoes": self.iteracoes,
            "avaliados": self.avaliados,
            "reinicios": self.expurgos,
            "custo_final": 0 if sucesso else self.melhor_custo_global,
        }
