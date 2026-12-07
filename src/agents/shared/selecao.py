from __future__ import annotations

import heapq
from itertools import islice
import math
import random
from typing import Callable, Iterator, Sequence, TypeVar

from model.params import Parametro

T = TypeVar("T")

METODOS_SELECAO: tuple[str, ...] = ("deterministica", "roleta", "torneio", "ranking", "boltzmann")
METODOS_ESTOCASTICOS: tuple[str, ...] = ("roleta", "torneio", "ranking", "boltzmann")


def parametros_selecao(
    padrao_metodo: str = "deterministica",
    padrao_elitismo: bool = True,
    padrao_torneio: int = 3,
    padrao_temperatura: float = 0.8,
) -> list[Parametro]:
    return [
        Parametro(
            "metodo_selecao",
            "Método de seleção",
            "escolha",
            padrao_metodo,
            opcoes=METODOS_SELECAO,
            ajuda="Critério de escolha dos estados: Determinística, Roleta, Torneio, Ranking ou Boltzmann.",
        ),
        Parametro(
            "elitismo",
            "Elitismo (preservar melhor)",
            "bool",
            padrao_elitismo,
            ajuda="Garante que o candidato de menor custo entre antes do sorteio estocástico.",
            ativo_quando={"metodo_selecao": METODOS_ESTOCASTICOS},
        ),
        Parametro(
            "tamanho_torneio",
            "Tamanho do torneio",
            "int",
            padrao_torneio,
            2,
            30,
            ajuda="Quantidade de candidatos sorteados em cada disputa (usado no método Torneio).",
            ativo_quando={"metodo_selecao": ("torneio",)},
        ),
        Parametro(
            "temperatura",
            "Temperatura (Boltzmann)",
            "float",
            padrao_temperatura,
            0.05,
            10.0,
            ajuda="Controla a pressão seletiva no método Boltzmann (maior = maior diversidade).",
            ativo_quando={"metodo_selecao": ("boltzmann",)},
        ),
    ]


def _uniforme_aberto(rng: random.Random) -> float:
    return min(max(rng.random(), 1e-12), 1.0 - 1e-12)


def _normalizar_metodo(metodo: str) -> str:
    if metodo == "estocastica":
        return "boltzmann"
    return metodo if metodo in METODOS_SELECAO else "deterministica"


def iterar_selecao(
    itens: Sequence[T],
    rng: random.Random,
    metodo: str = "deterministica",
    chave_custo: Callable[[T], float] = lambda x: float(getattr(x, "custo", x)),
    elitismo: bool = False,
    qtd_elite: int = 1,
    tamanho_torneio: int = 3,
    temperatura: float = 0.8,
) -> Iterator[T]:
    # Produz itens sem reposição segundo o método de seleção escolhido (avaliação preguiçosa)
    if not itens:
        return

    metodo_norm = _normalizar_metodo(metodo)
    avaliados = [(float(chave_custo(item)), rng.random(), idx) for idx, item in enumerate(itens)]

    if metodo_norm == "deterministica":
        avaliados.sort(key=lambda r: (r[0], r[1]))
        for _, _, idx in avaliados:
            yield itens[idx]
        return

    restantes = avaliados
    if elitismo and qtd_elite > 0:
        n_elite = min(int(qtd_elite), len(avaliados))
        elites = [min(avaliados)] if n_elite == 1 else heapq.nsmallest(n_elite, avaliados)
        indices_elite = {idx for _, _, idx in elites}
        for _, _, idx in elites:
            yield itens[idx]
        restantes = [r for r in avaliados if r[2] not in indices_elite]
        if not restantes:
            return

    if metodo_norm == "roleta":
        # Amostragem ponderada sem reposição proporcional à aptidão f = 1 / (1 + custo)
        chaves = [(-math.log(_uniforme_aberto(rng)) * (1.0 + max(0.0, c)), idx) for c, _, idx in restantes]
        chaves.sort(key=lambda par: par[0])
        for _, idx in chaves:
            yield itens[idx]
        return

    if metodo_norm == "ranking":
        # Ordena do melhor (posto M) ao pior (posto 1) e amostra proporcionalmente ao posto
        ordenados = sorted(restantes, key=lambda r: (r[0], r[1]))
        m = len(ordenados)
        chaves = [(-math.log(_uniforme_aberto(rng)) / float(m - pos), r[2]) for pos, r in enumerate(ordenados)]
        chaves.sort(key=lambda par: par[0])
        for _, idx in chaves:
            yield itens[idx]
        return

    if metodo_norm == "boltzmann":
        # Amostragem de Boltzmann sem reposição via Gumbel-Top-k (sem risco de overflow)
        temp = max(float(temperatura), 1e-3)
        custo_min = min(r[0] for r in restantes)
        chaves = [
            ((c - custo_min) / temp + math.log(-math.log(_uniforme_aberto(rng))), idx)
            for c, _, idx in restantes
        ]
        chaves.sort(key=lambda par: par[0])
        for _, idx in chaves:
            yield itens[idx]
        return

    # Método: torneio sem reposição em O(t) por vencedor sorteado
    t = max(2, int(tamanho_torneio))
    pool = list(restantes)
    while pool:
        if len(pool) <= t:
            pos_vencedor = min(range(len(pool)), key=lambda p: (pool[p][0], pool[p][1]))
        else:
            disputa = rng.sample(range(len(pool)), t)
            pos_vencedor = min(disputa, key=lambda p: (pool[p][0], pool[p][1]))
        yield itens[pool[pos_vencedor][2]]
        pool[pos_vencedor] = pool[-1]
        pool.pop()


def selecionar(
    itens: Sequence[T],
    quantidade: int,
    rng: random.Random,
    metodo: str = "deterministica",
    chave_custo: Callable[[T], float] = lambda x: float(getattr(x, "custo", x)),
    com_reposicao: bool = False,
    elitismo: bool = False,
    qtd_elite: int = 1,
    tamanho_torneio: int = 3,
    temperatura: float = 0.8,
) -> list[T]:
    # Seleciona `quantidade` itens (sem reposição para feixe/sobreviventes ou com reposição para pais no AG)
    if quantidade <= 0 or not itens:
        return []

    if not com_reposicao:
        return list(
            islice(
                iterar_selecao(
                    itens,
                    rng,
                    metodo=metodo,
                    chave_custo=chave_custo,
                    elitismo=elitismo,
                    qtd_elite=qtd_elite,
                    tamanho_torneio=tamanho_torneio,
                    temperatura=temperatura,
                ),
                quantidade,
            )
        )

    metodo_norm = _normalizar_metodo(metodo)
    avaliados = [(float(chave_custo(item)), rng.random(), idx) for idx, item in enumerate(itens)]
    escolhidos: list[T] = []

    if elitismo and qtd_elite > 0 and metodo_norm != "deterministica":
        n_elite = min(int(qtd_elite), quantidade, len(avaliados))
        elites = [min(avaliados)] if n_elite == 1 else heapq.nsmallest(n_elite, avaliados)
        escolhidos.extend(itens[idx] for _, _, idx in elites)

    falta = quantidade - len(escolhidos)
    if falta <= 0:
        return escolhidos

    if metodo_norm == "deterministica":
        avaliados.sort(key=lambda r: (r[0], r[1]))
        escolhidos.extend(itens[avaliados[i % len(avaliados)][2]] for i in range(falta))
        return escolhidos

    if metodo_norm == "roleta":
        pesos = [1.0 / (1.0 + max(0.0, c)) for c, _, _ in avaliados]
        escolhidos.extend(rng.choices(itens, weights=pesos, k=falta))
        return escolhidos

    if metodo_norm == "ranking":
        ordenados = sorted(avaliados, key=lambda r: (r[0], r[1]))
        m = len(ordenados)
        itens_ord = [itens[r[2]] for r in ordenados]
        pesos = [float(m - pos) for pos in range(m)]
        escolhidos.extend(rng.choices(itens_ord, weights=pesos, k=falta))
        return escolhidos

    if metodo_norm == "boltzmann":
        temp = max(float(temperatura), 1e-3)
        custo_min = min(r[0] for r in avaliados)
        pesos = [math.exp(-min(700.0, (c - custo_min) / temp)) for c, _, _ in avaliados]
        escolhidos.extend(rng.choices(itens, weights=pesos, k=falta))
        return escolhidos

    t = max(2, int(tamanho_torneio))
    amostra_tam = min(t, len(avaliados))
    for _ in range(falta):
        vencedor = min(rng.sample(avaliados, amostra_tam), key=lambda r: (r[0], r[1]))
        escolhidos.append(itens[vencedor[2]])
    return escolhidos
