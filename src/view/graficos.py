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


def grafico_progresso_feixe(metricas: Metricas) -> Figure:
    # Plota a convergência de conflitos (melhor/médio/pior) e a diversidade do feixe
    melhor = np.asarray(metricas.serie_custo, dtype=float)
    iteracoes = np.arange(len(melhor))
    tem_diversidade = len(metricas.serie_diversidade) == len(melhor)

    fig, (ax_custo, ax_div) = plt.subplots(1, 2, figsize=(10.5, 3.4))

    if len(metricas.serie_custo_pior) == len(melhor) and np.any(np.asarray(metricas.serie_custo_pior) > melhor):
        pior = np.asarray(metricas.serie_custo_pior, dtype=float)
        ax_custo.fill_between(iteracoes, melhor, pior, color="#5b8def", alpha=0.18, label="Faixa [melhor, pior]")

    if len(metricas.serie_custo_medio) == len(melhor):
        medio = np.asarray(metricas.serie_custo_medio, dtype=float)
        ax_custo.plot(iteracoes, medio, color="#e67e22", linestyle="--", linewidth=1.1, label="Custo médio")

    ax_custo.plot(iteracoes, melhor, color="#1f5fd1", linewidth=1.6, label="Melhor custo (conflitos)")
    ax_custo.axhline(0, color="#1e8449", linestyle="--", linewidth=0.9, label="Meta (0 conflitos)")

    if metricas.passos_escape:
        passos_marcados = metricas.passos_escape[:25]
        for idx, (passo, _) in enumerate(passos_marcados):
            if passo < len(iteracoes):
                ax_custo.axvline(
                    passo,
                    color="#8e44ad",
                    linestyle=":",
                    linewidth=0.9,
                    alpha=0.55,
                    label="Perturbação / reinício" if idx == 0 else None,
                )

    ax_custo.set_title("Convergência do Feixe (Conflitos)", fontsize=10)
    ax_custo.set_xlabel("Iteração")
    ax_custo.set_ylabel("Número de conflitos")
    ax_custo.set_ylim(-1, max(float(melhor.max(initial=1)), 4.0) * 1.08)
    ax_custo.legend(loc="upper right", fontsize=7.5)
    ax_custo.grid(alpha=0.3)

    largura_k = int(metricas.parametros.get("largura_feixe", 1))
    if tem_diversidade and largura_k > 1:
        div = np.asarray(metricas.serie_diversidade, dtype=float)
        ax_div.plot(iteracoes, div, color="#16a085", linewidth=1.4, label="Diversidade entre estados")
        ax_div.fill_between(iteracoes, 0, div, color="#16a085", alpha=0.12)
        ax_div.set_ylim(0, 105)
        ax_div.legend(loc="upper right", fontsize=7.5)
    else:
        ax_div.text(
            0.5,
            0.5,
            "k = 1 (estado único)\nDiversidade entre estados = 0%",
            ha="center",
            va="center",
            fontsize=9,
            color="#666666",
            transform=ax_div.transAxes,
        )
        ax_div.set_ylim(0, 100)

    ax_div.set_title(f"Diversidade do Feixe (k={largura_k})", fontsize=10)
    ax_div.set_xlabel("Iteração")
    ax_div.set_ylabel("Diferença média de Hamming (%)")
    ax_div.grid(alpha=0.3)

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
    # Compara esforço de busca e tempo de CPU entre execuções do histórico
    tem_feixe = "iteracoes" in tabela and tabela["iteracoes"].notna().any()
    if not tem_feixe:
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

    indices = np.arange(len(tabela))
    rotulos = [f"#{i + 1}" for i in indices]
    avaliados = tabela["avaliados"].fillna(tabela.get("tentativas", 0)).fillna(0).astype(float)
    tempos_ms = (tabela["tempo_agente_s"].fillna(0).astype(float) * 1000.0).clip(lower=0.1)

    fig, (ax_esforco, ax_tempo) = plt.subplots(1, 2, figsize=(10.2, 3.2))
    cores_barra = ["#27ae60" if bool(ok) else "#e67e22" for ok in tabela["sucesso"]]

    ax_esforco.bar(indices, avaliados.clip(lower=0.9), width=0.55, color="#1f5fd1", label="Estados/tentativas avaliados")
    ax_esforco.set_xticks(indices, rotulos)
    ax_esforco.set_yscale("log")
    ax_esforco.set_title("Esforço de busca por execução", fontsize=10)
    ax_esforco.set_xlabel("Execução")
    ax_esforco.set_ylabel("Avaliações (escala log)")
    ax_esforco.grid(axis="y", alpha=0.3)

    ax_tempo.bar(indices, tempos_ms, width=0.55, color=cores_barra)
    ax_tempo.set_xticks(indices, rotulos)
    ax_tempo.set_yscale("log")
    ax_tempo.set_title("Tempo de CPU do agente (verde = resolvido)", fontsize=10)
    ax_tempo.set_xlabel("Execução")
    ax_tempo.set_ylabel("Tempo CPU (ms, escala log)")
    ax_tempo.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    return fig
