from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from controller.controller import Controller
from view.estilo import cabecalho_secao, rotulo
from view.graficos import grafico_comparacao, grafico_progresso, grafico_progresso_feixe, mapa_calor
from view.navegacao import rodape_etapa
from view.painel_logs import formatar_duracao, formatar_numero, painel_logs_completos


def pagina_relatorio(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    cabecalho_secao(
        "Relatório",
        "Analise o comportamento do agente, compare execuções e consulte o rastro detalhado.",
    )

    _cabecalho_executivo(ctrl, paginas)

    aba_convergencia, aba_calor, aba_historico, aba_logs = st.tabs(
        [
            ":material/show_chart: Convergência",
            ":material/grid_view: Mapa de calor",
            ":material/history: Histórico",
            ":material/subject: Logs",
        ]
    )

    metricas = ctrl.metricas
    with aba_convergencia:
        if metricas is None or (not metricas.eh_busca_local and len(metricas.serie_preenchidas) < 2):
            st.caption("Execute um algoritmo na etapa Visual para gerar a curva de convergência.")
        elif metricas.eh_busca_local:
            st.pyplot(grafico_progresso_feixe(metricas), clear_figure=True, width="content")
            _resumo_analitico_feixe(metricas)
            if metricas.agente == "Algoritmo Genético":
                _relatorio_genetico(metricas)
        else:
            st.pyplot(grafico_progresso(metricas), clear_figure=True, width="content")

    with aba_calor:
        if metricas is None:
            st.caption("Nenhum dado espacial disponível antes de iniciar uma execução.")
        elif metricas.eh_busca_local:
            esq, dir_, _ = st.columns([1, 1, 0.45])
            esq.pyplot(
                mapa_calor(metricas.tentativas_por_celula, "Alterações no melhor por célula", "Blues"),
                clear_figure=True,
                width="content",
            )
            dir_.pyplot(
                mapa_calor(metricas.conflitos_por_celula, "Conflitos acumulados", "Reds"),
                clear_figure=True,
                width="content",
            )
            st.caption("Alterações e conflitos são contados nas grades exibidas, não em todos os indivíduos avaliados.")
        else:
            esq, dir_, _ = st.columns([1, 1, 0.45])
            esq.pyplot(
                mapa_calor(metricas.tentativas_por_celula, "Tentativas por célula", "Blues"),
                clear_figure=True,
                width="content",
            )
            dir_.pyplot(
                mapa_calor(metricas.desfeitas_por_celula, "Retrocessos por célula", "Reds"),
                clear_figure=True,
                width="content",
            )

    with aba_historico:
        _historico(ctrl)

    with aba_logs:
        painel_logs_completos(ctrl)

    rodape_etapa(paginas, voltar=("visual", "Voltar ao Visual"))


def _cabecalho_executivo(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    metricas = ctrl.metricas
    estado = ctrl.estado
    if metricas is None:
        return

    executor = ctrl.executor
    tempo_real = executor.tempo_real if executor else estado.resumo_final.get("tempo_real_s", 0.0)
    tempo_cpu = executor.tempo_agente if executor else estado.resumo_final.get("tempo_agente_s", 0.0)

    if estado.status == estado.STATUS_CONCLUIDO:
        veredito = "Resolvido" if estado.resumo_final.get("sucesso") else ("Tempo limite" if executor and executor.estourou_tempo else "Não resolvido")
    else:
        veredito = "Em pausa"

    esforco = metricas.avaliados if metricas.eh_busca_local else metricas.tentativas
    rotulo_esforco = "Avaliações" if metricas.eh_busca_local else "Tentativas"

    itens = [
        ("Resultado", veredito),
        (rotulo_esforco, formatar_numero(esforco)),
        ("Tempo do agente", f"{tempo_cpu:.3f}s"),
        ("Tempo real", formatar_duracao(tempo_real)),
    ]
    cartoes_html = "".join(f'<div class="cartao"><span>{nome}</span><b>{valor}</b></div>' for nome, valor in itens)
    st.markdown(f'<div class="grade-cartoes quatro">{cartoes_html}</div>', unsafe_allow_html=True)

    resumo_params = " · ".join(f"{k}={rotulo(v)}" for k, v in metricas.parametros.items())
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.caption(f"**{metricas.agente}** ({rotulo(metricas.dificuldade)}) — {resumo_params}")
        with st.container(horizontal=True, gap="small", width="content"):
            if st.button("Outro agente neste mapa", icon=":material/psychology:"):
                st.switch_page(paginas["agentes"])
            if st.button("Novo mapa", icon=":material/grid_on:"):
                st.switch_page(paginas["mapa"])


def _resumo_analitico_feixe(metricas) -> None:
    if not metricas.serie_custo:
        return
    custo_ini = metricas.serie_custo[0]
    custo_min = int(min(metricas.serie_custo))
    div_media = float(np.mean(metricas.serie_diversidade)) if metricas.serie_diversidade else 0.0
    genetico = metricas.agente == "Algoritmo Genético"
    viz_por_it = metricas.avaliados / max(metricas.iteracoes, 1)

    itens = [
        ("Penalidade inicial → mínima", f"{custo_ini} → {custo_min}"),
        ("Redução de penalidade", f"{custo_ini - custo_min}"),
        (("Gerações" if genetico else "Vizinhos / iteração"), str(metricas.iteracoes) if genetico else f"{viz_por_it:.1f}"),
        ("Diversidade média", f"{div_media:.1f}%"),
    ]
    cartoes_html = "".join(f'<div class="cartao"><span>{n}</span><b>{v}</b></div>' for n, v in itens)
    st.markdown(f'<div class="grade-cartoes quatro">{cartoes_html}</div>', unsafe_allow_html=True)


def _relatorio_genetico(metricas) -> None:
    st.subheader("Resultados do algoritmo genético")
    colunas = st.columns(3)
    colunas[0].metric("Avaliações contabilizadas", formatar_numero(metricas.avaliados))
    colunas[1].metric("Expurgos", formatar_numero(metricas.reinicios))
    menor = min(metricas.serie_custo + ([metricas.custo_final] if metricas.custo_final is not None else []))
    colunas[2].metric("Menor custo observado", str(menor))
    st.caption("O custo por geração corresponde ao melhor indivíduo da população; após um expurgo, ele pode aumentar. O menor custo observado inclui o resultado final informado pelo agente.")
    st.caption("A contagem de avaliações é uma estimativa das operações do agente: inclui pais cuja mutação pode não ocorrer e indivíduos gerados pelo expurgo.")
    tabela = _geracoes_genetico(metricas)
    st.dataframe(tabela, width="stretch", hide_index=True)
    st.download_button("Exportar gerações em CSV", tabela.to_csv(index=False).encode("utf-8-sig"),
                       "geracoes_algoritmo_genetico.csv", "text/csv", icon=":material/download:")


def _geracoes_genetico(metricas) -> pd.DataFrame:
    eventos = dict(metricas.passos_escape)
    def valor(serie, indice):
        return serie[indice] if indice < len(serie) else None
    return pd.DataFrame([
        {"geracao": i, "melhor_custo_populacao": custo,
         "custo_medio": valor(metricas.serie_custo_medio, i),
         "pior_custo": valor(metricas.serie_custo_pior, i),
         "diversidade_percentual": valor(metricas.serie_diversidade, i),
         "evento": eventos.get(i, "")}
        for i, custo in enumerate(metricas.serie_custo)
    ])


def _historico(ctrl: Controller) -> None:
    tabela = ctrl.tabela_historico()
    if tabela.empty:
        st.caption("Nenhuma execução concluída ainda nesta sessão.")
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
    colunas[0].download_button(
        "Exportar CSV",
        tabela.to_csv(index=False).encode("utf-8"),
        "historico_execucoes.csv",
        "text/csv",
        icon=":material/download:",
        width="stretch",
    )
    colunas[1].button(
        "Limpar histórico",
        icon=":material/delete:",
        width="stretch",
        on_click=ctrl.limpar_historico,
    )
