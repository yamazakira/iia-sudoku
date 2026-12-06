from agents.backtracking import Backtracking
from agents.busca_em_feixe import BuscaEmFeixe

AGENTES = {cls.NOME: cls for cls in (Backtracking, BuscaEmFeixe)}

ALGORITMOS_PREVISTOS = ("Backtracking", "Busca Gananciosa", "Busca em Feixe", "Algoritmo Genético")
