from __future__ import annotations

Grade = list[list[int]]
Posicao = tuple[int, int]


class Tabuleiro:
    TAMANHO = 9
    BLOCO = 3

    def __init__(self, grade: Grade, fixas: list[list[bool]] | None = None):
        self.grade: Grade = [linha[:] for linha in grade]
        self.fixas: list[list[bool]] = (
            [linha[:] for linha in fixas] if fixas else [[v != 0 for v in linha] for linha in grade]
        )

    @classmethod
    def vazio(cls) -> Tabuleiro:
        return cls([[0] * cls.TAMANHO for _ in range(cls.TAMANHO)])

    @classmethod
    def de_string(cls, texto: str) -> Tabuleiro:
        texto = texto.strip().replace(".", "0")
        if len(texto) != cls.TAMANHO ** 2 or not texto.isdigit():
            raise ValueError("O sudoku deve ter 81 dígitos")
        return cls([[int(texto[l * cls.TAMANHO + c]) for c in range(cls.TAMANHO)] for l in range(cls.TAMANHO)])

    def para_string(self) -> str:
        return "".join(str(v) for linha in self.grade for v in linha)

    def copia(self) -> Tabuleiro:
        return Tabuleiro(self.grade, self.fixas)

    def valor(self, l: int, c: int) -> int:
        return self.grade[l][c]

    def eh_fixa(self, l: int, c: int) -> bool:
        return self.fixas[l][c]

    def atribuir(self, l: int, c: int, v: int) -> None:
        if self.fixas[l][c]:
            raise ValueError(f"Célula ({l}, {c}) é fixa")
        self.grade[l][c] = v

    def limpar(self, l: int, c: int) -> None:
        self.atribuir(l, c, 0)

    def vazias(self) -> list[Posicao]:
        return [(l, c) for l in range(self.TAMANHO) for c in range(self.TAMANHO) if self.grade[l][c] == 0]

    def linha(self, l: int) -> list[int]:
        return self.grade[l][:]

    def coluna(self, c: int) -> list[int]:
        return [self.grade[l][c] for l in range(self.TAMANHO)]

    def bloco(self, l: int, c: int) -> list[int]:
        bl, bc = self.BLOCO * (l // self.BLOCO), self.BLOCO * (c // self.BLOCO)
        return [self.grade[i][j] for i in range(bl, bl + self.BLOCO) for j in range(bc, bc + self.BLOCO)]

    def vizinhos(self, l: int, c: int) -> set[Posicao]:
        bl, bc = self.BLOCO * (l // self.BLOCO), self.BLOCO * (c // self.BLOCO)
        resultado = {(l, j) for j in range(self.TAMANHO)} | {(i, c) for i in range(self.TAMANHO)}
        resultado |= {(i, j) for i in range(bl, bl + self.BLOCO) for j in range(bc, bc + self.BLOCO)}
        resultado.discard((l, c))
        return resultado

    def candidatos(self, l: int, c: int) -> set[int]:
        usados = {self.grade[i][j] for i, j in self.vizinhos(l, c)}
        return set(range(1, self.TAMANHO + 1)) - usados

    def pode_atribuir(self, l: int, c: int, v: int) -> bool:
        return all(self.grade[i][j] != v for i, j in self.vizinhos(l, c))

    def posicoes_em_conflito(self) -> set[Posicao]:
        conflitos: set[Posicao] = set()
        for l in range(self.TAMANHO):
            for c in range(self.TAMANHO):
                v = self.grade[l][c]
                if v and any(self.grade[i][j] == v for i, j in self.vizinhos(l, c)):
                    conflitos.add((l, c))
        return conflitos

    def conflitos(self) -> int:
        total = 0
        for i in range(self.TAMANHO):
            l, c = self.BLOCO * (i // self.BLOCO), self.BLOCO * (i % self.BLOCO)
            for grupo in (self.linha(i), self.coluna(i), self.bloco(l, c)):
                preenchidos = [v for v in grupo if v]
                total += len(preenchidos) - len(set(preenchidos))
        return total

    def completo(self) -> bool:
        return all(v for linha in self.grade for v in linha)

    def resolvido(self) -> bool:
        return self.completo() and self.conflitos() == 0

    def __eq__(self, outro: object) -> bool:
        return isinstance(outro, Tabuleiro) and self.grade == outro.grade

    def __str__(self) -> str:
        linhas = []
        for l in range(self.TAMANHO):
            if l and l % self.BLOCO == 0:
                linhas.append("------+-------+------")
            partes = [" ".join(str(v or ".") for v in self.grade[l][b:b + self.BLOCO]) for b in (0, 3, 6)]
            linhas.append(" | ".join(partes))
        return "\n".join(linhas)
