from __future__ import annotations

from typing import Any, Iterator

from agents.base import Agente
from model.board import Grade, Tabuleiro
from model.events import Estatisticas, Evento, Finalizado, Log, SubstituirGrade
from model.params import Parametro

Troca = tuple[int, int, int]

class BuscaLocal(Agente):
    NOME = "Busca Gananciosa"
    DESCRICAO = ("Busca local gulosa (subida de encosta): troca duas células da mesma linha sempre que isso "
                 "reduz os conflitos, aceita alguns movimentos laterais e reinicia quando trava.")
    PARAMETROS = [
        Parametro(nome="estrategia", rotulo="Escolha do vizinho", tipo="escolha", padrao="mais_ingreme",
                  opcoes=("mais_ingreme", "primeira_melhora"),
                  ajuda="Mais íngreme avalia todos os vizinhos; primeira melhora para no primeiro que reduz o custo."),
        Parametro(nome="max_laterais", rotulo="Movimentos laterais seguidos", tipo="int", padrao=50,
                  minimo=0, maximo=10_000, ajuda="Trocas de mesmo custo aceitas em sequência antes de reiniciar."),
        Parametro(nome="max_reinicios", rotulo="Máximo de reinícios", tipo="int", padrao=100,
                  minimo=0, maximo=100_000, ajuda="Quantas vezes recomeçar de um estado aleatório ao travar."),
        Parametro(nome="max_passos", rotulo="Máximo de passos", tipo="int", padrao=5_000,
                  minimo=1, maximo=10_000_000, ajuda="Cada passo é uma troca aplicada ou um reinício."),
        Parametro(nome="intervalo_estatisticas", rotulo="Intervalo de estatísticas", tipo="int", padrao=100,
                  minimo=1, maximo=100_000),
        Parametro(nome="semente", rotulo="Semente (-1 = aleatória)", tipo="int", padrao=-1,
                  minimo=-1, maximo=10**9),
    ]

    def __init__(self, tabuleiro: Tabuleiro, **params):
        super().__init__(tabuleiro, **params)
        tamanho = Tabuleiro.TAMANHO
        self.livres = [[coluna for coluna in range(tamanho) if not self.tab.eh_fixa(linha, coluna)]
                       for linha in range(tamanho)]
        self.faltantes = [sorted(set(range(1, tamanho + 1)) - set(self.tab.linha(linha)))
                          for linha in range(tamanho)]
        self.trocas: list[Troca] = [(linha, coluna_a, coluna_b)
                                    for linha, colunas in enumerate(self.livres)
                                    for indice, coluna_a in enumerate(colunas)
                                    for coluna_b in colunas[indice + 1:]]
        self.avaliacoes = 0
        self.passos = 0
        self.reinicios = 0
        self.melhor_custo: int | None = None

    def _entrada_invalida(self) -> str | None:
        if self.tab.conflitos():
            return "O tabuleiro inicial possui conflitos entre as pistas."
        return None

    def _estado_aleatorio(self) -> Tabuleiro:
        estado = self.tab.copia()

        for linha, colunas in enumerate(self.livres):
            valores = self.faltantes[linha][:]
            self.rng.shuffle(valores)

            for coluna, valor in zip(colunas, valores):
                estado.atribuir(l=linha, c=coluna, v=valor)

        return estado

    def _custo(self, estado: Tabuleiro) -> int:
        self.avaliacoes += 1

        return estado.conflitos()

    def _trocar(self, estado: Tabuleiro, linha: int, coluna_a: int, coluna_b: int) -> None:
        valor_a, valor_b = estado.valor(linha, coluna_a), estado.valor(linha, coluna_b)
        estado.atribuir(l=linha, c=coluna_a, v=valor_b)
        estado.atribuir(l=linha, c=coluna_b, v=valor_a)

    def _escolher_troca(self, estado: Tabuleiro, custo_atual: int) -> tuple[Troca | None, int]:
        candidatas = self.trocas[:]
        self.rng.shuffle(candidatas)
        primeira_melhora = self.params["estrategia"] == "primeira_melhora"
        melhor: Troca | None = None
        melhor_custo = custo_atual

        for troca in candidatas:
            linha, coluna_a, coluna_b = troca
            self._trocar(estado=estado, linha=linha, coluna_a=coluna_a, coluna_b=coluna_b)
            custo = self._custo(estado)
            self._trocar(estado=estado, linha=linha, coluna_a=coluna_a, coluna_b=coluna_b)

            if melhor is None or custo < melhor_custo:
                melhor, melhor_custo = troca, custo

                if primeira_melhora and custo < custo_atual:
                    break

        return melhor, melhor_custo

    def resolver(self) -> Iterator[Evento]:
        parametros = self.params
        yield Log(f"Busca local iniciada: vizinho={parametros['estrategia']}, "
                  f"laterais={parametros['max_laterais']}, reinícios={parametros['max_reinicios']}, "
                  f"passos={parametros['max_passos']}")
        erro = self._entrada_invalida()

        if erro:
            yield Log(erro, "erro")
            yield Finalizado(sucesso=False, grade=_copiar(self.tab.grade), resumo=self._resumo())
            return

        atual = self._estado_aleatorio()
        custo = self._custo(atual)
        melhor, self.melhor_custo = atual.copia(), custo

        yield Log(f"{len(self.tab.vazias())} células livres, {len(self.trocas)} vizinhos por estado, "
                  f"custo inicial {custo}.")
        yield SubstituirGrade(grade=_copiar(atual.grade), rotulo="Estado inicial", custo=custo)

        laterais = 0
        motivo = "solucao"

        while custo > 0:
            if self.passos >= parametros["max_passos"]:
                motivo = "passos"
                break

            if not self.trocas:
                motivo = "sem_trocas"
                break

            troca, custo_vizinho = self._escolher_troca(estado=atual, custo_atual=custo)

            if custo_vizinho < custo or (custo_vizinho == custo and laterais < parametros["max_laterais"]):
                movimento = "melhora" if custo_vizinho < custo else "lateral"
                laterais = 0 if custo_vizinho < custo else laterais + 1
                linha, coluna_a, coluna_b = troca
                self._trocar(estado=atual, linha=linha, coluna_a=coluna_a, coluna_b=coluna_b)
                custo = custo_vizinho

            elif self.reinicios < parametros["max_reinicios"]:
                self.reinicios += 1
                movimento = "reinício"
                yield Log(f"Mínimo local com {custo} conflitos; reinício {self.reinicios}.", "aviso")
                atual, laterais = self._estado_aleatorio(), 0
                custo = self._custo(atual)

            else:
                motivo = "reinicios"
                break

            self.passos += 1
            if custo < self.melhor_custo:
                melhor, self.melhor_custo = atual.copia(), custo
            yield SubstituirGrade(grade=_copiar(atual.grade), custo=custo,
                                  rotulo=f"Passo {self.passos} · {movimento} · reinício {self.reinicios}")
            if movimento == "reinício" or self.passos % parametros["intervalo_estatisticas"] == 0:
                yield self._estatisticas(custo)

        yield self._estatisticas(custo)
        if melhor.grade != atual.grade:
            yield SubstituirGrade(grade=_copiar(melhor.grade), rotulo="Melhor estado", custo=self.melhor_custo)

        yield self._log_final(motivo)
        yield Finalizado(sucesso=self.melhor_custo == 0, grade=_copiar(melhor.grade), resumo=self._resumo())

    def _log_final(self, motivo: str) -> Log:
        feito = f"{self.passos} passos e {self.reinicios} reinícios"
        if motivo == "solucao":
            return Log(f"Solução encontrada após {feito}.", "sucesso")

        causa = {
            "passos": "Limite de passos atingido",
            "reinicios": "Limite de reinícios atingido",
            "sem_trocas": "Nenhuma linha tem duas células livres para trocar",
        }[motivo]

        return Log(f"{causa} após {feito}. Melhor estado com {self.melhor_custo} conflitos.", "aviso")

    def _estatisticas(self, custo: int) -> Estatisticas:
        return Estatisticas({**self._resumo(), "custo": custo})

    def _resumo(self) -> dict[str, Any]:
        return {
            "passos": self.passos,
            "reinicios": self.reinicios,
            "avaliacoes": self.avaliacoes,
            "melhor_custo": self.melhor_custo,
        }

def _copiar(grade: Grade) -> Grade:
    return [linha[:] for linha in grade]
