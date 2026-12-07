from agents.backtracking import Backtracking
from agents.busca_local import BuscaLocal

AGENTES = {cls.NOME: cls for cls in (Backtracking, BuscaLocal)}

ALGORITMOS_PREVISTOS = ("Backtracking", "Busca Gananciosa", "Busca em Feixe", "Algoritmo Genético")
