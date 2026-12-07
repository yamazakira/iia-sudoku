from __future__ import annotations

from typing import Any

import pandas as pd

from agents import AGENTES
from config import LIMITE_LOGS, LIMITE_TRACE
from controller.executor import Executor
from data.gerar_sudoku import GeradorSudoku
from metrics.observador import Metricas
from model.board import Grade, Tabuleiro
from model.events import Atribuir, Estatisticas, Evento, Finalizado, Log, Remover, SubstituirGrade
from model.state import EstadoApp


class Controller:
    def __init__(self, estado: EstadoApp | None = None):
        # Cria o estado da aplicação, os parâmetros padrão e um primeiro sudoku
        self.estado = estado or EstadoApp()
        self.executor: Executor | None = None
        self.metricas: Metricas | None = None
        self.historico: list[dict[str, Any]] = []
        self.ultima_celula: tuple[int, int] | None = None
        for nome, agente in AGENTES.items():
            self.estado.valores_parametros.setdefault(nome, agente.parametros_padrao())
        self.estado.algoritmo_selecionado = next(iter(AGENTES))
        self.gerar_sudoku("medio")

    def selecionar_algoritmo(self, nome: str) -> None:
        if nome not in AGENTES or nome == self.estado.algoritmo_selecionado:
            return
        if self.estado.em_execucao:
            self.parar()
        self.estado.algoritmo_selecionado = nome

    def definir_parametros(self, valores: dict[str, Any]) -> None:
        agente = AGENTES[self.estado.algoritmo_selecionado]
        atuais = self.estado.valores_parametros.setdefault(agente.NOME, agente.parametros_padrao())
        mudou = False
        convertidos: dict[str, Any] = {}
        for spec in agente.PARAMETROS:
            if spec.nome in valores:
                novo = spec.converter(valores[spec.nome])
                convertidos[spec.nome] = novo
                if atuais.get(spec.nome) != novo:
                    mudou = True
        if mudou and self.estado.em_execucao:
            self.parar()
        atuais.update(convertidos)

    def restaurar_parametros_padrao(self) -> None:
        agente = AGENTES[self.estado.algoritmo_selecionado]
        padroes = agente.parametros_padrao()
        if self.estado.valores_parametros.get(agente.NOME) != padroes and self.estado.em_execucao:
            self.parar()
        self.estado.valores_parametros[agente.NOME] = padroes

    def gerar_sudoku(self, dificuldade: str, semente: int | None = None) -> None:
        # Gera um novo sudoku aleatório e o carrega na tela
        tabuleiro, solucao = GeradorSudoku(semente).gerar(dificuldade)
        self._carregar(tabuleiro, solucao, dificuldade)
        self.log(f"Sudoku gerado ({dificuldade}) com {81 - len(tabuleiro.vazias())} pistas.")

    def carregar_texto(self, texto: str) -> bool:
        # Carrega um sudoku a partir de uma string de 81 dígitos
        try:
            tabuleiro = Tabuleiro.de_string(texto)
        except ValueError as erro:
            self.log(str(erro), "erro")
            return False
        self._carregar(tabuleiro, None, "manual")
        self.log(f"Sudoku carregado com {81 - len(tabuleiro.vazias())} pistas.")
        return True

    def carregar_grade(self, grade: Grade) -> bool:
        # Carrega um sudoku editado manualmente na tela
        tabuleiro = Tabuleiro([[int(v) if 0 <= int(v) <= 9 else 0 for v in linha] for linha in grade])
        self._carregar(tabuleiro, None, "manual")
        if tabuleiro.conflitos():
            self.log("O sudoku editado possui números repetidos.", "aviso")
            return False
        self.log(f"Sudoku editado com {81 - len(tabuleiro.vazias())} pistas.")
        return True

    def _carregar(self, tabuleiro: Tabuleiro, solucao: Grade | None, dificuldade: str) -> None:
        # Cancela a execução atual e coloca um novo tabuleiro no estado
        self._descartar_execucao()
        self.estado.carregar(tabuleiro, solucao, dificuldade)
        self.ultima_celula = None

    def iniciar(self) -> None:
        # Cria o agente selecionado com os parâmetros atuais e prepara a execução
        estado = self.estado
        self._descartar_execucao()
        estado.reiniciar_exibicao()
        nome = estado.algoritmo_selecionado
        agente_cls = AGENTES[nome]
        parametros = {**agente_cls.parametros_padrao(), **estado.valores_parametros.get(nome, {})}
        estado.valores_parametros[nome] = parametros
        agente = agente_cls(estado.tabuleiro_original, **parametros)
        self.metricas = Metricas.para(nome, estado.tabuleiro_original.grade, estado.dificuldade, parametros)
        self.executor = Executor(agente.resolver(), observadores=[self.metricas])
        estado.status = EstadoApp.STATUS_PAUSADO

    def executar(self) -> None:
        # Coloca a execução em modo contínuo, iniciando-a se necessário
        if self.executor is None or self.estado.status == EstadoApp.STATUS_CONCLUIDO:
            self.iniciar()
        self.estado.status = EstadoApp.STATUS_RODANDO
        self.executor.iniciar_cronometro()

    def pausar(self) -> None:
        # Pausa a execução contínua mantendo o agente no ponto atual
        if self.estado.status == EstadoApp.STATUS_RODANDO:
            self.estado.status = EstadoApp.STATUS_PAUSADO
            if self.executor is not None:
                self.executor.pausar_cronometro()

    def passo(self, quantidade: int = 1) -> None:
        # Avança a execução em uma quantidade fixa de passos e pausa
        if self.executor is None or self.estado.status == EstadoApp.STATUS_CONCLUIDO:
            self.iniciar()
        if self.executor is not None:
            self.executor.pausar_cronometro()
        self.estado.status = EstadoApp.STATUS_PAUSADO
        self.avancar(quantidade)

    def resolver_direto(self) -> None:
        # Executa o agente até o fim sem animação
        if self.executor is None or self.estado.status == EstadoApp.STATUS_CONCLUIDO:
            self.iniciar()
        self._aplicar(self.executor.rodar_ate_fim())

    def parar(self) -> None:
        # Interrompe a execução e volta o tabuleiro ao estado inicial
        self._descartar_execucao()
        self.estado.reiniciar_exibicao()
        self.ultima_celula = None

    def avancar(self, quantidade: int) -> int:
        # Puxa eventos do agente e aplica no estado, devolvendo quantos foram aplicados
        if self.executor is None or self.executor.terminado:
            return 0
        eventos = self.executor.avancar(quantidade)
        self._aplicar(eventos)
        return len(eventos)

    def _descartar_execucao(self) -> None:
        # Fecha o gerador do agente atual, se houver
        if self.executor is not None and not self.executor.terminado:
            self.executor.cancelar()
        self.executor = None
        self.metricas = None

    def _aplicar(self, eventos: list[Evento]) -> None:
        # Traduz cada evento do agente em mudanças no estado exibido
        estado = self.estado
        base = (self.executor.passos if self.executor else 0) - len(eventos)
        for indice, evento in enumerate(eventos, start=1):
            self._registrar_trace(evento, max(base + indice, indice))
            match evento:
                case Atribuir(linha=l, coluna=c, valor=v, tipo=tipo):
                    estado.grade_exibida[l][c] = v
                    estado.destaques[(l, c)] = tipo
                    self.ultima_celula = (l, c)
                case Remover(linha=l, coluna=c):
                    estado.grade_exibida[l][c] = 0
                    estado.destaques[(l, c)] = "retrocesso"
                    self.ultima_celula = (l, c)
                case SubstituirGrade(grade=grade, rotulo=rotulo, custo=custo, dados=dados):
                    primeira_grade = estado.custo_atual is None
                    alteradas = [
                        (l, c)
                        for l in range(9)
                        for c in range(9)
                        if not estado.tabuleiro_original.eh_fixa(l, c) and estado.grade_exibida[l][c] != grade[l][c]
                    ]
                    estado.grade_exibida = [linha[:] for linha in grade]
                    estado.rotulo_grade = rotulo
                    estado.custo_atual = custo
                    estado.destaques.clear()
                    if not primeira_grade and alteradas:
                        for pos in alteradas:
                            estado.destaques[pos] = "troca"
                        self.ultima_celula = alteradas[-1]
                    else:
                        self.ultima_celula = None
                    if dados:
                        estado.estatisticas.update(dados)
                case Log(mensagem=mensagem, nivel=nivel):
                    self.log(mensagem, nivel)
                case Estatisticas(dados=dados):
                    estado.estatisticas.update(dados)
                case Finalizado():
                    self._finalizar(evento)

    def _registrar_trace(self, evento: Evento, passo: int) -> None:
        # Escreve no log em tempo real cada alteração feita pelo agente no tabuleiro
        match evento:
            case Atribuir(linha=l, coluna=c, valor=v, tipo="dedução"):
                texto, nivel = f"Dedução: L{l + 1} C{c + 1} ← {v}", "sucesso"
            case Atribuir(linha=l, coluna=c, valor=v):
                texto, nivel = f"Tentativa: L{l + 1} C{c + 1} ← {v}", "info"
            case Remover(linha=l, coluna=c):
                texto, nivel = f"Retrocesso: apaga L{l + 1} C{c + 1}", "erro"
            case SubstituirGrade(rotulo=rotulo, custo=custo, dados=dados):
                especial = dados.get("evento_especial") if dados else ""
                if custo == 0:
                    nivel = "sucesso"
                elif especial in ("perturbação", "reinício", "expurgo"):
                    nivel = "aviso"
                else:
                    nivel = "info"
                texto = f"{rotulo} (penalidade={custo})"
            case Finalizado(sucesso=sucesso):
                texto, nivel = f"Fim: {'resolvido' if sucesso else 'sem solução'}", "aviso"
            case _:
                return
        self.estado.adicionar_trace(f"#{passo:<7} {texto}", nivel, LIMITE_TRACE)

    def _finalizar(self, evento: Finalizado) -> None:
        # Registra o resultado final no estado e no histórico de execuções
        estado = self.estado
        if evento.grade:
            estado.grade_exibida = [linha[:] for linha in evento.grade]
        estado.destaques.clear()
        self.ultima_celula = None
        if "custo_final" in evento.resumo and evento.resumo["custo_final"] is not None:
            estado.custo_atual = int(evento.resumo["custo_final"])
        estado.status = EstadoApp.STATUS_CONCLUIDO
        if self.executor is not None:
            self.executor.pausar_cronometro()
        tempo_real = self.executor.tempo_real if self.executor else 0.0
        tempo_agente = self.executor.tempo_agente if self.executor else 0.0
        timeout = bool(self.executor and self.executor.estourou_tempo)
        estado.resumo_final = {"sucesso": evento.sucesso, **evento.resumo,
                               "tempo_real_s": round(tempo_real, 3), "tempo_agente_s": round(tempo_agente, 4)}
        if evento.sucesso and estado.solucao_conhecida and evento.grade != estado.solucao_conhecida:
            self.log("A solução encontrada difere da solução do gerador.", "aviso")
        if self.metricas is not None:
            self.historico.append(self.metricas.linha_historico(tempo_real, tempo_agente, timeout))

    def log(self, mensagem: str, nivel: str = "info") -> None:
        # Adiciona uma linha ao painel de logs
        self.estado.adicionar_log(mensagem, nivel, LIMITE_LOGS)

    def tabela_historico(self) -> pd.DataFrame:
        # Devolve o histórico de execuções como DataFrame
        return pd.DataFrame(self.historico)

    def limpar_historico(self) -> None:
        # Apaga o histórico de execuções
        self.historico.clear()

    @property
    def progresso(self) -> tuple[int, int]:
        # Quantidade de células preenchidas e total de células
        preenchidas = sum(1 for linha in self.estado.grade_exibida for v in linha if v)
        return preenchidas, 81
