from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import random
from typing import Sequence

from model.board import Grade, Posicao, Tabuleiro


@dataclass(frozen=True)
class MapaBlocos:
    blocos_livres: list[list[Posicao]]
    blocos_faltantes: list[list[int]]
    pares_por_bloco: list[list[tuple[Posicao, Posicao]]]
    blocos_com_pares: list[int]
    posicoes_livres: list[Posicao]
    indice_pos: dict[Posicao, int]

    @classmethod
    def de_tabuleiro(cls, tabuleiro: Tabuleiro) -> MapaBlocos:
        blocos_livres: list[list[Posicao]] = []
        blocos_faltantes: list[list[int]] = []
        pares_por_bloco: list[list[tuple[Posicao, Posicao]]] = []
        for bl in (0, 3, 6):
            for bc in (0, 3, 6):
                fixos = {
                    tabuleiro.valor(bl + i, bc + j)
                    for i in range(3)
                    for j in range(3)
                    if tabuleiro.eh_fixa(bl + i, bc + j)
                }
                livres = [
                    (bl + i, bc + j)
                    for i in range(3)
                    for j in range(3)
                    if not tabuleiro.eh_fixa(bl + i, bc + j)
                ]
                faltantes = [v for v in range(1, 10) if v not in fixos]
                pares = [(livres[i], livres[j]) for i in range(len(livres)) for j in range(i + 1, len(livres))]
                blocos_livres.append(livres)
                blocos_faltantes.append(faltantes)
                pares_por_bloco.append(pares)

        blocos_com_pares = [idx for idx, pares in enumerate(pares_por_bloco) if pares]
        posicoes_livres = [p for livres in blocos_livres for p in livres]
        indice_pos = {p: idx for idx, p in enumerate(posicoes_livres)}
        return cls(blocos_livres, blocos_faltantes, pares_por_bloco, blocos_com_pares, posicoes_livres, indice_pos)


@dataclass
class EstadoLocal:
    grade: Grade
    cont_linha: list[list[int]]
    cont_coluna: list[list[int]]
    custo: int
    assinatura: tuple[int, ...]
    penalidade_pares: bool = False

    @property
    def aptidao(self) -> float:
        return 1.0 / (1.0 + max(0, self.custo))

    @classmethod
    def criar(cls, grade: Grade, posicoes_livres: list[Posicao], penalidade_pares: bool = False) -> EstadoLocal:
        cont_linha = [[0] * 10 for _ in range(9)]
        cont_coluna = [[0] * 10 for _ in range(9)]
        for l in range(9):
            linha = grade[l]
            cl = cont_linha[l]
            for c in range(9):
                v = linha[c]
                if v:
                    cl[v] += 1
                    cont_coluna[c][v] += 1
        custo = 0
        for i in range(9):
            cl = cont_linha[i]
            cc = cont_coluna[i]
            for v in range(1, 10):
                if cl[v] > 1:
                    custo += cl[v] * (cl[v] - 1) // 2 if penalidade_pares else cl[v] - 1
                if cc[v] > 1:
                    custo += cc[v] * (cc[v] - 1) // 2 if penalidade_pares else cc[v] - 1
        assinatura = tuple(grade[l][c] for l, c in posicoes_livres)
        return cls(grade, cont_linha, cont_coluna, custo, assinatura, penalidade_pares)

    @classmethod
    def aleatorio(cls, tabuleiro: Tabuleiro, mapa: MapaBlocos, rng: random.Random, penalidade_pares: bool = False) -> EstadoLocal:
        grade = [linha[:] for linha in tabuleiro.grade]
        for livres, faltantes in zip(mapa.blocos_livres, mapa.blocos_faltantes):
            valores = faltantes[:]
            rng.shuffle(valores)
            for (l, c), v in zip(livres, valores):
                grade[l][c] = v
        return cls.criar(grade, mapa.posicoes_livres, penalidade_pares)

    def celula_em_conflito(self, l: int, c: int) -> bool:
        v = self.grade[l][c]
        return self.cont_linha[l][v] > 1 or self.cont_coluna[c][v] > 1

    def delta_troca(self, l1: int, c1: int, l2: int, c2: int) -> int:
        v1 = self.grade[l1][c1]
        v2 = self.grade[l2][c2]
        if v1 == v2:
            return 0
        if self.penalidade_pares:
            delta = 0
            if l1 != l2:
                delta += -(self.cont_linha[l1][v1] - 1) + self.cont_linha[l1][v2]
                delta += -(self.cont_linha[l2][v2] - 1) + self.cont_linha[l2][v1]
            if c1 != c2:
                delta += -(self.cont_coluna[c1][v1] - 1) + self.cont_coluna[c1][v2]
                delta += -(self.cont_coluna[c2][v2] - 1) + self.cont_coluna[c2][v1]
            return delta
        delta = 0
        if l1 != l2:
            cl1 = self.cont_linha[l1]
            cl2 = self.cont_linha[l2]
            if cl1[v1] >= 2:
                delta -= 1
            if cl1[v2] >= 1:
                delta += 1
            if cl2[v2] >= 2:
                delta -= 1
            if cl2[v1] >= 1:
                delta += 1
        if c1 != c2:
            cc1 = self.cont_coluna[c1]
            cc2 = self.cont_coluna[c2]
            if cc1[v1] >= 2:
                delta -= 1
            if cc1[v2] >= 1:
                delta += 1
            if cc2[v2] >= 2:
                delta -= 1
            if cc2[v1] >= 1:
                delta += 1
        return delta

    def aplicar_troca(
        self,
        l1: int,
        c1: int,
        l2: int,
        c2: int,
        novo_custo: int,
        indice_pos: dict[Posicao, int],
    ) -> EstadoLocal:
        nova_grade = [linha[:] for linha in self.grade]
        v1 = nova_grade[l1][c1]
        v2 = nova_grade[l2][c2]
        nova_grade[l1][c1] = v2
        nova_grade[l2][c2] = v1

        nova_cl = [linha[:] for linha in self.cont_linha]
        nova_cc = [coluna[:] for coluna in self.cont_coluna]
        if l1 != l2:
            nova_cl[l1][v1] -= 1
            nova_cl[l1][v2] += 1
            nova_cl[l2][v2] -= 1
            nova_cl[l2][v1] += 1
        if c1 != c2:
            nova_cc[c1][v1] -= 1
            nova_cc[c1][v2] += 1
            nova_cc[c2][v2] -= 1
            nova_cc[c2][v1] += 1

        assinatura_lista = list(self.assinatura)
        assinatura_lista[indice_pos[(l1, c1)]] = v2
        assinatura_lista[indice_pos[(l2, c2)]] = v1
        return EstadoLocal(nova_grade, nova_cl, nova_cc, novo_custo, tuple(assinatura_lista), self.penalidade_pares)


def perturbar_estado(
    estado: EstadoLocal,
    mapa: MapaBlocos,
    rng: random.Random,
    min_trocas: int = 2,
    max_trocas: int = 4,
    focar_conflitos: bool = True,
) -> EstadoLocal:
    if not mapa.blocos_com_pares:
        return estado
    atual = estado
    blocos_conflito = (
        [b for b in mapa.blocos_com_pares if any(atual.celula_em_conflito(l, c) for l, c in mapa.blocos_livres[b])]
        if focar_conflitos
        else []
    )
    passos = rng.randint(min_trocas, max(min_trocas, max_trocas))
    for _ in range(passos):
        if blocos_conflito and rng.random() < 0.75:
            bloco = rng.choice(blocos_conflito)
        else:
            bloco = rng.choice(mapa.blocos_com_pares)
        (l1, c1), (l2, c2) = rng.choice(mapa.pares_por_bloco[bloco])
        novo_custo = atual.custo + atual.delta_troca(l1, c1, l2, c2)
        atual = atual.aplicar_troca(l1, c1, l2, c2, novo_custo, mapa.indice_pos)
    return atual


def cruzar_blocos(
    pai1: EstadoLocal,
    pai2: EstadoLocal,
    mapa: MapaBlocos,
    rng: random.Random,
    ponto_unico: bool = False,
) -> EstadoLocal:
    # Crossover preservando blocos 3x3 inteiros (útil para Algoritmo Genético)
    nova_grade = [linha[:] for linha in pai1.grade]
    corte = rng.randint(1, 8) if ponto_unico else -1
    bloco_idx = 0
    for bl in (0, 3, 6):
        for bc in (0, 3, 6):
            usar_pai2 = (bloco_idx >= corte) if ponto_unico else (rng.random() < 0.5)
            if usar_pai2:
                for i in range(3):
                    for j in range(3):
                        nova_grade[bl + i][bc + j] = pai2.grade[bl + i][bc + j]
            bloco_idx += 1
    if pai1.penalidade_pares != pai2.penalidade_pares:
        raise ValueError("Os pais devem usar a mesma função de penalidade")
    return EstadoLocal.criar(nova_grade, mapa.posicoes_livres, pai1.penalidade_pares)


def diversidade_populacao(estados: Sequence[EstadoLocal], num_livres: int) -> float:
    m = len(estados)
    if m <= 1 or num_livres == 0:
        return 0.0
    total_pares = m * (m - 1)
    diferencas = 0
    for pos_idx in range(num_livres):
        contagem = Counter(estado.assinatura[pos_idx] for estado in estados)
        iguais = sum(freq * (freq - 1) for freq in contagem.values())
        diferencas += total_pares - iguais
    return round(100.0 * diferencas / (num_livres * total_pares), 2)
