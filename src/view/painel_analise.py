from __future__ import annotations

import streamlit as st

from controller.controller import Controller
from view.graficos import grafico_comparacao, grafico_progresso, mapa_calor


def painel_analise(ctrl: Controller) -> None:
    # Desenha as abas de gráficos da execução atual e do histórico
    st.subheader("Análise")
    aba_progresso, aba_calor, aba_historico = st.tabs(["📈 Progresso", "🔥 Mapa de calor", "🗂 Histórico"])
    metricas = ctrl.metricas
    rodando = ctrl.estado.status == ctrl.estado.STATUS_RODANDO
    with aba_progresso:
        if metricas is None or len(metricas.serie_preenchidas) < 2:
            st.caption("Execute um algoritmo para ver o progresso.")
        elif rodando:
            st.caption("O gráfico é atualizado quando a execução é pausada ou concluída.")
        else:
            st.pyplot(grafico_progresso(metricas), clear_figure=True, width="content")
    with aba_calor:
        if metricas is None or rodando:
            st.caption("Disponível com a execução pausada ou concluída.")
        else:
            esquerda, direita, _ = st.columns([1, 1, 0.6])
            esquerda.pyplot(mapa_calor(metricas.tentativas_por_celula, "Tentativas por célula"),
                            clear_figure=True, width="content")
            direita.pyplot(mapa_calor(metricas.desfeitas_por_celula, "Retrocessos por célula", "Reds"),
                           clear_figure=True, width="content")
    with aba_historico:
        _historico(ctrl)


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
        execucoes=("sucesso", "size"), taxa_sucesso=("sucesso", "mean"),
        tentativas_media=("tentativas", "mean"), tempo_medio_s=("tempo_real_s", "mean"))
    st.caption("Médias por agente e dificuldade")
    st.dataframe(agrupado.style.format({"taxa_sucesso": "{:.0%}", "tentativas_media": "{:.1f}",
                                        "tempo_medio_s": "{:.4f}"}), width="stretch")
    colunas = st.columns(2)
    colunas[0].download_button("⬇ Baixar CSV", tabela.to_csv(index=False).encode("utf-8"),
                               "historico_execucoes.csv", "text/csv", width="stretch")
    colunas[1].button("Limpar histórico", width="stretch", on_click=ctrl.limpar_historico)
