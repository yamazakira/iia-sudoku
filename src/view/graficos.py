from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from metrics.observador import Metricas


def _estilizar_eixo(eixo: Axes, apenas_y: bool = False) -> None:
    eixo.spines["top"].set_visible(False)
    eixo.spines["right"].set_visible(False)
    eixo.spines["left"].set_color("#cbd5e1")
    eixo.spines["bottom"].set_color("#cbd5e1")
    eixo.tick_params(colors="#475569", labelsize=8.5)
    eixo.xaxis.label.set_color("#475569")
    eixo.yaxis.label.set_color("#475569")
    eixo.title.set_color("#0f172a")
    eixo.grid(axis="y" if apenas_y else "both", color="#e2e8f0", linestyle="--", linewidth=0.8)
    eixo.set_axisbelow(True)


def grafico_progresso(metricas: Metricas) -> Figure:
    preenchidas = np.asarray(metricas.serie_preenchidas)
    desfeitas = np.asarray(metricas.serie_desfeitas)
    passos = np.arange(len(preenchidas))

    fig, eixo = plt.subplots(figsize=(7.4, 3.2))
    fig.patch.set_facecolor("#ffffff")
    _estilizar_eixo(eixo)

    eixo.plot(passos, preenchidas, color="#2563eb", linewidth=1.4, label="Células preenchidas")
    eixo.axhline(81, color="#16a34a", linestyle="--", linewidth=0.9, label="Meta (81)")
    eixo.set_ylim(min(preenchidas.min(initial=0), metricas.preenchidas_iniciais) - 2, 83)
    eixo.set_xlabel("Passo do agente", fontsize=8.5)
    eixo.set_ylabel("Preenchidas", fontsize=8.5)

    secundario = eixo.twinx()
    secundario.spines["top"].set_visible(False)
    secundario.spines["left"].set_visible(False)
    secundario.spines["bottom"].set_visible(False)
    secundario.spines["right"].set_color("#fecaca")
    secundario.tick_params(colors="#b91c1c", labelsize=8)
    secundario.plot(passos, desfeitas, color="#dc2626", linewidth=1.0, alpha=0.65, label="Retrocessos (acum.)")
    secundario.set_ylabel("Retrocessos", color="#b91c1c", fontsize=8.5)

    linhas = eixo.get_lines()[:2] + secundario.get_lines()
    eixo.legend(linhas, [l.get_label() for l in linhas], loc="lower right", fontsize=8, frameon=False)
    fig.tight_layout()
    return fig


def grafico_progresso_feixe(metricas: Metricas) -> Figure:
    genetico = metricas.agente == "Algoritmo Genético"
    melhor = np.asarray(metricas.serie_custo, dtype=float)
    iteracoes = np.arange(len(melhor))
    tem_diversidade = len(metricas.serie_diversidade) == len(melhor)

    fig, (ax_custo, ax_div) = plt.subplots(1, 2, figsize=(10.2, 3.3))
    fig.patch.set_facecolor("#ffffff")
    _estilizar_eixo(ax_custo)
    _estilizar_eixo(ax_div)

    if len(metricas.serie_custo_pior) == len(melhor) and np.any(np.asarray(metricas.serie_custo_pior) > melhor):
        pior = np.asarray(metricas.serie_custo_pior, dtype=float)
        ax_custo.fill_between(iteracoes, melhor, pior, color="#93c5fd", alpha=0.22, label="Faixa [melhor, pior]")

    if len(metricas.serie_custo_medio) == len(melhor):
        medio = np.asarray(metricas.serie_custo_medio, dtype=float)
        ax_custo.plot(iteracoes, medio, color="#d97706", linestyle="--", linewidth=1.1, label="Custo médio")

    ax_custo.plot(iteracoes, melhor, color="#2563eb", linewidth=1.6, label="Melhor custo")
    ax_custo.axhline(0, color="#16a34a", linestyle="--", linewidth=0.9, label="Meta (0)")

    if metricas.passos_escape:
        for idx, (passo, _) in enumerate(metricas.passos_escape[:25]):
            if passo < len(iteracoes):
                ax_custo.axvline(
                    passo,
                    color="#7c3aed",
                    linestyle=":",
                    linewidth=0.9,
                    alpha=0.5,
                    label=("Expurgo" if genetico else "Perturbação / reinício") if idx == 0 else None,
                )

    ax_custo.set_title("Convergência da população" if genetico else "Convergência do Feixe", fontsize=9.5, fontweight="bold")
    ax_custo.set_xlabel("Geração" if genetico else "Iteração", fontsize=8.5)
    ax_custo.set_ylabel("Penalidade", fontsize=8.5)
    max_custo = max(melhor.max(initial=1), max(metricas.serie_custo_pior, default=0), max(metricas.serie_custo_medio, default=0))
    ax_custo.set_ylim(-1, max(float(max_custo), 4.0) * 1.08)
    ax_custo.legend(loc="upper right", fontsize=7.5, frameon=False)

    largura_k = int(metricas.parametros.get("tamanho_populacao" if genetico else "largura_feixe", 1))
    if tem_diversidade and largura_k > 1:
        div = np.asarray(metricas.serie_diversidade, dtype=float)
        ax_div.plot(iteracoes, div, color="#0d9488", linewidth=1.4, label="Diversidade")
        ax_div.fill_between(iteracoes, 0, div, color="#5eead4", alpha=0.18)
        ax_div.set_ylim(0, 105)
        ax_div.legend(loc="upper right", fontsize=7.5, frameon=False)
    else:
        ax_div.text(
            0.5,
            0.5,
            "k = 1 (estado único)\nDiversidade = 0%",
            ha="center",
            va="center",
            fontsize=8.5,
            color="#64748b",
            transform=ax_div.transAxes,
        )
        ax_div.set_ylim(0, 100)

    ax_div.set_title(f"Diversidade da população (n={largura_k})" if genetico else f"Diversidade do Feixe (k={largura_k})", fontsize=9.5, fontweight="bold")
    ax_div.set_xlabel("Geração" if genetico else "Iteração", fontsize=8.5)
    ax_div.set_ylabel("Diferença de Hamming (%)", fontsize=8.5)

    fig.tight_layout()
    return fig


def mapa_calor(matriz: np.ndarray, titulo: str, cor: str = "Blues") -> Figure:
    fig, eixo = plt.subplots(figsize=(3.5, 3.5))
    fig.patch.set_facecolor("#ffffff")
    imagem = eixo.imshow(matriz, cmap=cor, vmin=0)
    maximo = matriz.max() if matriz.size else 0
    for (l, c), valor in np.ndenumerate(matriz):
        if valor:
            eixo.text(
                c,
                l,
                str(valor),
                ha="center",
                va="center",
                fontsize=7,
                color="white" if valor > maximo * 0.6 else "#0f172a",
            )
    for i in (2.5, 5.5):
        eixo.axhline(i, color="#334155", linewidth=1.4)
        eixo.axvline(i, color="#334155", linewidth=1.4)
    for spine in eixo.spines.values():
        spine.set_color("#334155")
        spine.set_linewidth(1.2)
    eixo.set_xticks(range(9), range(1, 10))
    eixo.set_yticks(range(9), range(1, 10))
    eixo.tick_params(colors="#64748b", labelsize=8, length=0)
    eixo.set_title(titulo, fontsize=9.5, fontweight="bold", color="#0f172a", pad=8)
    barra = fig.colorbar(imagem, ax=eixo, fraction=0.046, pad=0.04)
    barra.outline.set_visible(False)
    barra.ax.tick_params(labelsize=7.5, colors="#64748b")
    fig.tight_layout()
    return fig


def grafico_comparacao(tabela: pd.DataFrame) -> Figure:
    tem_feixe = "iteracoes" in tabela and tabela["iteracoes"].notna().any()
    if not tem_feixe:
        colunas = [c for c in ("tentativas", "deducoes", "retrocessos") if c in tabela]
        dados = tabela[colunas].fillna(0).astype(float)
        indices = np.arange(len(dados))
        largura = 0.72 / max(len(colunas), 1)
        fig, eixo = plt.subplots(figsize=(7.2, 3.1))
        fig.patch.set_facecolor("#ffffff")
        _estilizar_eixo(eixo, apenas_y=True)
        cores = {"tentativas": "#2563eb", "deducoes": "#16a34a", "retrocessos": "#dc2626"}
        for i, coluna in enumerate(colunas):
            eixo.bar(
                indices + i * largura,
                dados[coluna].clip(lower=0.9),
                largura,
                label=coluna.capitalize(),
                color=cores[coluna],
                edgecolor="none",
            )
        eixo.set_xticks(indices + largura * (len(colunas) - 1) / 2, [f"#{i + 1}" for i in indices])
        eixo.set_yscale("log")
        eixo.set_xlabel("Execução", fontsize=8.5)
        eixo.set_ylabel("Quantidade (escala log)", fontsize=8.5)
        eixo.legend(fontsize=8, frameon=False)
        fig.tight_layout()
        return fig

    indices = np.arange(len(tabela))
    rotulos = [f"#{i + 1}" for i in indices]
    avaliados = tabela["avaliados"].fillna(tabela.get("tentativas", 0)).fillna(0).astype(float)
    tempos_ms = (tabela["tempo_agente_s"].fillna(0).astype(float) * 1000.0).clip(lower=0.1)

    fig, (ax_esforco, ax_tempo) = plt.subplots(1, 2, figsize=(10.0, 3.1))
    fig.patch.set_facecolor("#ffffff")
    _estilizar_eixo(ax_esforco, apenas_y=True)
    _estilizar_eixo(ax_tempo, apenas_y=True)
    cores_barra = ["#16a34a" if bool(ok) else "#d97706" for ok in tabela["sucesso"]]

    ax_esforco.bar(indices, avaliados.clip(lower=0.9), width=0.5, color="#2563eb")
    ax_esforco.set_xticks(indices, rotulos)
    ax_esforco.set_yscale("log")
    ax_esforco.set_title("Esforço de busca por execução", fontsize=9.5, fontweight="bold")
    ax_esforco.set_xlabel("Execução", fontsize=8.5)
    ax_esforco.set_ylabel("Avaliações (escala log)", fontsize=8.5)

    ax_tempo.bar(indices, tempos_ms, width=0.5, color=cores_barra)
    ax_tempo.set_xticks(indices, rotulos)
    ax_tempo.set_yscale("log")
    ax_tempo.set_title("Tempo do agente (verde = resolvido)", fontsize=9.5, fontweight="bold")
    ax_tempo.set_xlabel("Execução", fontsize=8.5)
    ax_tempo.set_ylabel("Tempo do agente (ms, escala log)", fontsize=8.5)

    fig.tight_layout()
    return fig
