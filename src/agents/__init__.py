from agents.backtracking import Backtracking
from agents.busca_local import BuscaLocal
from agents.busca_em_feixe import BuscaEmFeixe
from agents.algoritmo_genetico import AlgoritmoGenetico

AGENTES = {cls.NOME: cls for cls in (Backtracking, BuscaEmFeixe, AlgoritmoGenetico, BuscaLocal)}

ALGORITMOS_PREVISTOS = ("Backtracking", "Busca Gananciosa", "Busca em Feixe", "Algoritmo Genético")
