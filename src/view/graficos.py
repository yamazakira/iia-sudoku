from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from metrics.observador import Metricas


def grafico_progresso(metricas: Metricas) -> Figure:
    # Plota as células preenchidas e as desfeitas ao longo dos passos do agente
    preenchidas = np.asarray(metricas.serie_preenchidas)
    desfeitas = np.asarray(metricas.serie_desfeitas)
    passos = np.arange(len(preenchidas))
    fig, eixo = plt.subplots(figsize=(7, 3.2))
    eixo.plot(passos, preenchidas, color="#1f5fd1", linewidth=1.2, label="Células preenchidas")
    eixo.axhline(81, color="#1e8449", linestyle="--", linewidth=0.8)
    eixo.set_ylim(min(preenchidas.min(initial=0), metricas.preenchidas_iniciais) - 2, 83)
    eixo.set_xlabel("Passo (evento do agente)")
    eixo.set_ylabel("Preenchidas")
    secundario = eixo.twinx()
    secundario.plot(passos, desfeitas, color="#c0392b", linewidth=1, alpha=0.7, label="Desfeitas (acumulado)")
    secundario.set_ylabel("Desfeitas", color="#c0392b")
    linhas = eixo.get_lines()[:1] + secundario.get_lines()
    eixo.legend(linhas, [l.get_label() for l in linhas], loc="lower right", fontsize=8)
    eixo.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def mapa_calor(matriz: np.ndarray, titulo: str, cor: str = "Blues") -> Figure:
    # Plota uma matriz 9x9 como mapa de calor com divisões dos blocos
    fig, eixo = plt.subplots(figsize=(3.6, 3.6))
    imagem = eixo.imshow(matriz, cmap=cor, vmin=0)
    maximo = matriz.max() if matriz.size else 0
    for (l, c), valor in np.ndenumerate(matriz):
        if valor:
            eixo.text(c, l, str(valor), ha="center", va="center", fontsize=7,
                      color="white" if valor > maximo * 0.6 else "black")
    for i in (2.5, 5.5):
        eixo.axhline(i, color="black", linewidth=1.5)
        eixo.axvline(i, color="black", linewidth=1.5)
    eixo.set_xticks(range(9), range(1, 10))
    eixo.set_yticks(range(9), range(1, 10))
    eixo.set_title(titulo, fontsize=10)
    fig.colorbar(imagem, ax=eixo, fraction=0.046, pad=0.04)
    fig.tight_layout()
    return fig


def grafico_comparacao(tabela: pd.DataFrame) -> Figure:
    # Compara tentativas, deduções e retrocessos das execuções do histórico
    colunas = [c for c in ("tentativas", "deducoes", "retrocessos") if c in tabela]
    dados = tabela[colunas].fillna(0).astype(float)
    indices = np.arange(len(dados))
    largura = 0.8 / max(len(colunas), 1)
    fig, eixo = plt.subplots(figsize=(7, 3.2))
    cores = {"tentativas": "#1f5fd1", "deducoes": "#27ae60", "retrocessos": "#c0392b"}
    for i, coluna in enumerate(colunas):
        eixo.bar(indices + i * largura, dados[coluna].clip(lower=0.9), largura, label=coluna, color=cores[coluna])
    eixo.set_xticks(indices + largura * (len(colunas) - 1) / 2, [f"#{i + 1}" for i in indices])
    eixo.set_yscale("log")
    eixo.set_xlabel("Execução")
    eixo.set_ylabel("Quantidade (escala log)")
    eixo.legend(fontsize=8)
    eixo.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    return fig
