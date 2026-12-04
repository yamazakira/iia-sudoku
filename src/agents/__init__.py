from agents.backtracking import Backtracking

AGENTES = {cls.NOME: cls for cls in (Backtracking,)}

ALGORITMOS_PREVISTOS = ("Backtracking", "Busca Gananciosa", "Busca em Feixe", "Algoritmo Genético")
