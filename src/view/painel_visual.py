from __future__ import annotations

import html
import re

import streamlit as st

from config import INTERVALOS_S
from controller.controller import Controller
from model.board import Tabuleiro
from view.estilo import cabecalho_secao, html_badge_status
from view.navegacao import rodape_etapa
from view.painel_logs import caixa_linhas, formatar_duracao, formatar_numero
from view.tabuleiro import html_tabuleiro

ALGORITMOS_LOCAIS = {"Busca em Feixe", "Algoritmo Genético"}


def pagina_visual(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    estado = ctrl.estado
    cabecalho_secao(
        "Visual",
        f"Execute {estado.algoritmo_selecionado} passo a passo ou continuamente sem distrações.",
    )

    _barra_controles(ctrl)

    rodando = estado.status == estado.STATUS_RODANDO
    # Garante um intervalo mínimo seguro de 0.15s para evitar fila de renderização no navegador
    intervalo = max(estado.intervalo_s, 0.15) if rodando else None
    st.fragment(run_every=intervalo)(_painel_execucao_ao_vivo)(ctrl, paginas)

    rodape_etapa(
        paginas,
        voltar=("configs", "Configs"),
        avancar=("relatorio", "Relatório"),
    )


def _barra_controles(ctrl: Controller) -> None:
    estado = ctrl.estado
    rodando = estado.status == estado.STATUS_RODANDO

    with st.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            with st.container(horizontal=True, gap="small", vertical_alignment="center", width="content"):
                if rodando:
                    st.button("Pausar", icon=":material/pause:", type="primary", on_click=ctrl.pausar)
                else:
                    rotulo_acao = "Continuar" if estado.status == estado.STATUS_PAUSADO else "Executar"
                    st.button(rotulo_acao, icon=":material/play_arrow:", type="primary", on_click=ctrl.executar)

                st.button(
                    f"Passo (+{estado.passos_clique})",
                    icon=":material/skip_next:",
                    disabled=rodando,
                    on_click=ctrl.passo,
                    args=(int(estado.passos_clique),),
                )
                st.button(
                    "Resolver direto",
                    icon=":material/bolt:",
                    disabled=rodando,
                    on_click=ctrl.resolver_direto,
                )
                st.button(
                    "Reiniciar",
                    icon=":material/replay:",
                    disabled=estado.status == estado.STATUS_PARADO,
                    on_click=ctrl.parar,
                )

            with st.popover("Velocidade", icon=":material/speed:"):
                estado.intervalo_s = float(
                    st.select_slider(
                        "Intervalo entre quadros (s)",
                        options=INTERVALOS_S,
                        value=estado.intervalo_s,
                    )
                )
                estado.passos_atualizacao = int(
                    st.slider(
                        "Passos por atualização",
                        min_value=1,
                        max_value=500,
                        value=estado.passos_atualizacao,
                    )
                )
                estado.passos_clique = int(
                    st.number_input(
                        "Passos no botão Passo",
                        min_value=1,
                        max_value=10_000,
                        value=estado.passos_clique,
                        step=1,
                    )
                )


def _limpar_numero_legenda(tabuleiro_html: str) -> str:
    """Substitui o dígito ilustrativo '9' na legenda de conflito por '!' para não confundir com um contador."""
    return re.sub(
        r"(>)\s*9\s*(</[^>]+>\s*(?:<[^>]+>\s*)*Conflito)",
        r"\1!\2",
        tabuleiro_html,
    )


def _painel_execucao_ao_vivo(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    estado = ctrl.estado
    if estado.status == estado.STATUS_RODANDO:
        ctrl.avancar(estado.passos_atualizacao)
        if estado.status != estado.STATUS_RODANDO:
            st.rerun()

    preenchidas, total = ctrl.progresso
    col_tabuleiro, col_telemetria = st.columns([1.15, 0.85], gap="large")

    with col_tabuleiro:
        tabuleiro_html = html_tabuleiro(estado, ctrl.ultima_celula, mostrar_legenda=True)
        st.markdown(_limpar_numero_legenda(tabuleiro_html), unsafe_allow_html=True)

        if estado.custo_atual is not None:
            exibido = Tabuleiro(estado.grade_exibida, estado.tabuleiro_original.fixas)
            sem_conflito = total - len(exibido.posicoes_em_conflito())

            st.progress(
                sem_conflito / total,
                text=f"{sem_conflito}/{total} células sem conflito",
            )
            if estado.algoritmo_selecionado == "Algoritmo Genético":
                st.caption("Penalidade: número de pares de células com valores iguais em cada linha e coluna. Por exemplo, três números iguais na mesma linha formam 3 pares. Zero indica solução válida; o número de células em conflito é uma medida diferente.")
        else:
            st.progress(preenchidas / total, text=f"{preenchidas}/{total} células preenchidas")

    with col_telemetria:
        _renderizar_telemetria(ctrl)
        _resumo_populacao_compacto(estado.estatisticas, estado.algoritmo_selecionado)
        _banner_resultado(ctrl, paginas)

        with st.expander("Passos recentes", expanded=False, icon=":material/terminal:"):
            caixa_linhas(estado.trace or estado.logs, 40)


def _renderizar_telemetria(ctrl: Controller) -> None:
    """Agrupa o cabeçalho de contexto e os cartões essenciais em um único st.markdown para reduzir roundtrips."""
    metricas = ctrl.metricas
    estado = ctrl.estado
    executor = ctrl.executor

    rotulo_passo = (
        f'<span class="chip-contexto">{html.escape(estado.rotulo_grade)}</span>'
        if estado.rotulo_grade
        else ""
    )
    topo_html = f'<div class="contexto-topo">{html_badge_status(estado.status)}{rotulo_passo}</div>'

    if metricas is None:
        modo_local = estado.algoritmo_selecionado in ALGORITMOS_LOCAIS
        itens = (
            [("Penalidade", "—"), ("Gerações" if estado.algoritmo_selecionado == "Algoritmo Genético" else "Iterações", "0"), ("Avaliados", "0"), ("Tempo do agente", "0.00s")]
            if modo_local
            else [("Tentativas", "0"), ("Deduções", "0"), ("Retrocessos", "0"), ("Tempo do agente", "0.00s")]
        )
    else:
        tempo_agente = executor.tempo_agente if executor else estado.resumo_final.get("tempo_agente_s", 0.0)
        tempo_real = executor.tempo_real if executor else estado.resumo_final.get("tempo_real_s", 0.0)
        if metricas.eh_busca_local:
            if estado.resumo_final.get("sucesso"):
                custo_exibido = 0
            elif estado.custo_atual is not None:
                custo_exibido = estado.custo_atual
            else:
                custo_exibido = metricas.custo_final or 0

            rotulo_iter = "Gerações" if estado.algoritmo_selecionado == "Algoritmo Genético" else "Iterações"
            itens = [
                ("Penalidade", formatar_numero(custo_exibido)),
                (rotulo_iter, formatar_numero(metricas.iteracoes)),
                ("Avaliados", formatar_numero(metricas.avaliados)),
                ("Agente / Real", f"{tempo_agente:.2f}s · {formatar_duracao(tempo_real)}"),
            ]
        else:
            itens = [
                ("Tentativas", formatar_numero(metricas.tentativas)),
                ("Deduções", formatar_numero(metricas.deducoes)),
                ("Retrocessos", formatar_numero(metricas.desfeitas)),
                ("Agente / Real", f"{tempo_agente:.2f}s · {formatar_duracao(tempo_real)}"),
            ]

    cartoes_html = "".join(f'<div class="cartao"><span>{nome}</span><b>{valor}</b></div>' for nome, valor in itens)
    st.markdown(f'{topo_html}<div class="grade-cartoes">{cartoes_html}</div>', unsafe_allow_html=True)


def _resumo_populacao_compacto(estatisticas: dict, algoritmo: str) -> None:
    custos = estatisticas.get("custos_feixe")
    if not custos:
        return

    k_total = estatisticas.get("largura_feixe", len(custos))
    diversidade = estatisticas.get("diversidade")
    melhor = custos[0]
    pior = estatisticas.get("custo_pior", custos[-1])

    eh_genetico = algoritmo == "Algoritmo Genético"
    etiqueta_grupo = f"População <b>N={k_total}</b>" if eh_genetico else f"Feixe <b>k={k_total}</b>"
    titulo_expander = "Detalhes dos indivíduos na população" if eh_genetico else "Detalhes dos estados no feixe"

    partes = [f"<span>{etiqueta_grupo}</span>", f"<span>Faixa de penalidade: <b>{melhor}–{pior}</b></span>"]
    if diversidade is not None and k_total > 1:
        partes.append(f"<span>Diversidade: <b>{diversidade:.1f}%</b></span>")
    st.markdown(f'<div class="resumo-feixe">{"<span>·</span>".join(partes)}</div>', unsafe_allow_html=True)

    if len(custos) > 1:
        with st.expander(titulo_expander, expanded=False):
            pilulas = []
            for idx, c in enumerate(custos[:12]):
                classe = "zero" if c == 0 else ("melhor" if idx == 0 else "")
                pilulas.append(f'<span class="feixe-pilula {classe}">#{idx + 1}: {c}</span>')
            if k_total > 12:
                pilulas.append(f'<span class="feixe-pilula">+{k_total - 12}</span>')
            st.markdown(f'<div class="feixe-barra">{"".join(pilulas)}</div>', unsafe_allow_html=True)


def _banner_resultado(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    estado = ctrl.estado
    metricas = ctrl.metricas
    if estado.resumo_final:
        if estado.resumo_final.get("sucesso"):
            st.success("Solução encontrada.")
        elif metricas and metricas.eh_busca_local and metricas.custo_final is not None:
            st.warning(f"Encerrado sem zerar a penalidade (último resultado: {metricas.custo_final}).")
        else:
            st.error("Execução encerrada sem encontrar solução.")

        if st.button("Ver Relatório Completo", icon=":material/analytics:", type="primary", use_container_width=True):
            st.switch_page(paginas["relatorio"])
    elif estado.status == estado.STATUS_PAUSADO and metricas is not None:
        if st.button("Inspecionar gráficos parciais", icon=":material/analytics:", use_container_width=True):
            st.switch_page(paginas["relatorio"])
