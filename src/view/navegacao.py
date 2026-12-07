from __future__ import annotations

import html

import streamlit as st

from controller.controller import Controller
from view.estilo import ROTULOS_STATUS, rotulo

ORDEM_ETAPAS: tuple[tuple[str, str], ...] = (
    ("mapa", "Mapa"),
    ("agentes", "Agentes"),
    ("configs", "Configs"),
    ("visual", "Visual"),
    ("relatorio", "Relatório"),
)


def cabecalho_etapas(ctrl: Controller, etapa_ativa: str, paginas: dict[str, st.Page]) -> None:
    estado = ctrl.estado
    pistas = 81 - len(estado.tabuleiro_original.vazias())
    origem = rotulo(estado.dificuldade) if estado.dificuldade else "Mapa"

    chips = [
        f"{origem} · {pistas} pistas",
        estado.algoritmo_selecionado,
    ]
    if estado.status in (estado.STATUS_PAUSADO, estado.STATUS_CONCLUIDO):
        chips.append(ROTULOS_STATUS[estado.status])

    chips_html = "".join(f'<span class="chip-contexto">{html.escape(c)}</span>' for c in chips if c)

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.markdown(
            f'<div class="contexto-topo"><span class="titulo-marca">Sudoku IA</span>{chips_html}</div>',
            unsafe_allow_html=True,
        )
        with st.container(horizontal=True, gap="xxsmall", vertical_alignment="center", width="content"):
            for indice, (chave, nome_etapa) in enumerate(ORDEM_ETAPAS):
                if indice > 0:
                    st.markdown('<p class="separador-etapa">›</p>', unsafe_allow_html=True)
                ativa = chave == etapa_ativa
                if st.button(
                    nome_etapa,
                    key=f"nav_etapa_{chave}",
                    type="primary" if ativa else "secondary",
                ):
                    if not ativa:
                        st.switch_page(paginas[chave])

    st.markdown('<div class="linha-topo"></div>', unsafe_allow_html=True)


def rodape_etapa(
    paginas: dict[str, st.Page],
    voltar: tuple[str, str] | None = None,
    avancar: tuple[str, str] | None = None,
) -> None:
    st.markdown('<div class="linha-rodape"></div>', unsafe_allow_html=True)
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        if voltar is not None:
            chave_voltar, texto_voltar = voltar
            if st.button(texto_voltar, key=f"voltar_{chave_voltar}", type="tertiary", icon=":material/arrow_back:"):
                st.switch_page(paginas[chave_voltar])
        else:
            st.empty()

        if avancar is not None:
            chave_avancar, texto_avancar = avancar
            if st.button(
                texto_avancar,
                key=f"avancar_{chave_avancar}",
                type="primary",
                icon=":material/arrow_forward:",
                icon_position="right",
            ):
                st.switch_page(paginas[chave_avancar])
