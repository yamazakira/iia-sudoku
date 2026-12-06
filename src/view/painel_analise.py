from __future__ import annotations

import numpy as np
import streamlit as st

from controller.controller import Controller
from view.graficos import grafico_comparacao, grafico_progresso, grafico_progresso_feixe, mapa_calor


def painel_analise(ctrl: Controller) -> None:
    # Desenha as abas de gráficos da execução atual e do histórico
    st.subheader("Análise")
    aba_progresso, aba_calor, aba_historico = st.tabs(["📈 Progresso", "🔥 Mapa de calor", "🗂 Histórico"])
    metricas = ctrl.metricas
    rodando = ctrl.estado.status == ctrl.estado.STATUS_RODANDO
    with aba_progresso:
        if metricas is None or (not metricas.eh_busca_local and len(metricas.serie_preenchidas) < 2):
            st.caption("Execute um algoritmo para ver o progresso.")
        elif rodando:
            st.caption("O gráfico é atualizado quando a execução é pausada ou concluída.")
        elif metricas.eh_busca_local:
            st.pyplot(grafico_progresso_feixe(metricas), clear_figure=True, width="content")
            _resumo_analitico_feixe(metricas)
        else:
            st.pyplot(grafico_progresso(metricas), clear_figure=True, width="content")
    with aba_calor:
        if metricas is None or rodando:
            st.caption("Disponível com a execução pausada ou concluída.")
        elif metricas.eh_busca_local:
            esquerda, direita, _ = st.columns([1, 1, 0.6])
            esquerda.pyplot(mapa_calor(metricas.tentativas_por_celula, "Trocas por célula", "Blues"),
                            clear_figure=True, width="content")
            direita.pyplot(mapa_calor(metricas.conflitos_por_celula, "Conflitos acumulados por célula", "Reds"),
                           clear_figure=True, width="content")
        else:
            esquerda, direita, _ = st.columns([1, 1, 0.6])
            esquerda.pyplot(mapa_calor(metricas.tentativas_por_celula, "Tentativas por célula"),
                            clear_figure=True, width="content")
            direita.pyplot(mapa_calor(metricas.desfeitas_por_celula, "Retrocessos por célula", "Reds"),
                           clear_figure=True, width="content")
    with aba_historico:
        _historico(ctrl)


def _resumo_analitico_feixe(metricas) -> None:
    if not metricas.serie_custo:
        return
    custo_ini = metricas.serie_custo[0]
    custo_min = int(min(metricas.serie_custo))
    div_media = float(np.mean(metricas.serie_diversidade)) if metricas.serie_diversidade else 0.0
    viz_por_it = metricas.avaliados / max(metricas.iteracoes, 1)
    colunas = st.columns(4)
    colunas[0].metric("Conflito inicial → mínimo", f"{custo_ini} → {custo_min}")
    colunas[1].metric("Redução de conflitos", f"{custo_ini - custo_min}")
    colunas[2].metric("Vizinhos / iteração", f"{viz_por_it:.1f}")
    colunas[3].metric("Diversidade média", f"{div_media:.1f}%")


def _historico(ctrl: Controller) -> None:
    # Mostra a tabela de execuções, o gráfico comparativo e o download em CSV
    tabela = ctrl.tabela_historico()
    if tabela.empty:
        st.caption("Nenhuma execução concluída ainda.")
        return
    tabela.index = [f"#{i + 1}" for i in range(len(tabela))]
    st.dataframe(tabela, width="stretch")
    st.pyplot(grafico_comparacao(tabela), clear_figure=True, width="content")
    agrupado = tabela.groupby(["agente", "dificuldade"]).agg(
        execucoes=("sucesso", "size"),
        taxa_sucesso=("sucesso", "mean"),
        avaliados_media=("tentativas", "mean"),
        tempo_cpu_medio_s=("tempo_agente_s", "mean"),
        tempo_real_medio_s=("tempo_real_s", "mean"),
    )
    st.caption("Médias por agente e dificuldade")
    st.dataframe(
        agrupado.style.format(
            {
                "taxa_sucesso": "{:.0%}",
                "avaliados_media": "{:.1f}",
                "tempo_cpu_medio_s": "{:.4f}",
                "tempo_real_medio_s": "{:.3f}",
            }
        ),
        width="stretch",
    )
    colunas = st.columns(2)
    colunas[0].download_button("⬇ Baixar CSV", tabela.to_csv(index=False).encode("utf-8"),
                               "historico_execucoes.csv", "text/csv", width="stretch")
    colunas[1].button("Limpar histórico", width="stretch", on_click=ctrl.limpar_historico)
