from __future__ import annotations

import random

from model.board import Grade, Tabuleiro


class GeradorSudoku:
    DIFICULDADES = {"facil": 40, "medio": 32, "dificil": 27, "extremo": 24}

    def __init__(self, semente: int | None = None):
        self.rng = random.Random(semente)

    def gerar(self, dificuldade: str = "medio") -> tuple[Tabuleiro, Grade]:
        if dificuldade not in self.DIFICULDADES:
            raise ValueError(f"Dificuldade inválida: {dificuldade}")
        completo = self.gerar_completo()
        solucao = [linha[:] for linha in completo.grade]
        puzzle = self._remover_pistas(completo, self.DIFICULDADES[dificuldade])
        return Tabuleiro(puzzle.grade), solucao

    def gerar_completo(self) -> Tabuleiro:
        tabuleiro = Tabuleiro.vazio()
        self._preencher(tabuleiro)
        return tabuleiro

    def contar_solucoes(self, tabuleiro: Tabuleiro, limite: int = 2) -> int:
        vazias = tabuleiro.vazias()
        if not vazias:
            return 1
        l, c = min(vazias, key=lambda p: len(tabuleiro.candidatos(*p)))
        total = 0
        for v in tabuleiro.candidatos(l, c):
            tabuleiro.grade[l][c] = v
            total += self.contar_solucoes(tabuleiro, limite - total)
            if total >= limite:
                break
        tabuleiro.grade[l][c] = 0
        return total

    def tem_solucao_unica(self, tabuleiro: Tabuleiro) -> bool:
        return self.contar_solucoes(tabuleiro.copia()) == 1

    def _preencher(self, tabuleiro: Tabuleiro) -> bool:
        vazias = tabuleiro.vazias()
        if not vazias:
            return True
        l, c = min(vazias, key=lambda p: len(tabuleiro.candidatos(*p)))
        valores = list(tabuleiro.candidatos(l, c))
        self.rng.shuffle(valores)
        for v in valores:
            tabuleiro.grade[l][c] = v
            if self._preencher(tabuleiro):
                return True
        tabuleiro.grade[l][c] = 0
        return False

    def _remover_pistas(self, tabuleiro: Tabuleiro, pistas_alvo: int) -> Tabuleiro:
        puzzle = tabuleiro.copia()
        posicoes = [(l, c) for l in range(Tabuleiro.TAMANHO) for c in range(Tabuleiro.TAMANHO)]
        self.rng.shuffle(posicoes)
        pistas = len(posicoes)
        for l, c in posicoes:
            if pistas <= pistas_alvo:
                break
            valor = puzzle.grade[l][c]
            puzzle.grade[l][c] = 0
            if self.tem_solucao_unica(puzzle):
                pistas -= 1
            else:
                puzzle.grade[l][c] = valor
        return puzzle


def gerar_sudoku(dificuldade: str = "medio", semente: int | None = None) -> tuple[Tabuleiro, Grade]:
    return GeradorSudoku(semente).gerar(dificuldade)
