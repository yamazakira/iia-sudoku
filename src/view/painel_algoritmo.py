from __future__ import annotations

import streamlit as st

from agents import AGENTES, ALGORITMOS_PREVISTOS
from controller.controller import Controller


def painel_algoritmo(ctrl: Controller) -> None:
    # Desenha os botões de seleção dos algoritmos em uma grade 2x2
    estado = ctrl.estado
    st.subheader("Algoritmo")
    colunas = st.columns(2)
    for i, nome in enumerate(ALGORITMOS_PREVISTOS):
        implementado = nome in AGENTES
        colunas[i % 2].button(
            nome,
            key=f"algoritmo_{nome}",
            type="primary" if nome == estado.algoritmo_selecionado else "secondary",
            disabled=not implementado or estado.em_execucao,
            help=None if implementado else "Ainda não implementado",
            width="stretch",
            on_click=ctrl.selecionar_algoritmo,
            args=(nome,),
        )
    st.caption(AGENTES[estado.algoritmo_selecionado].DESCRICAO)
