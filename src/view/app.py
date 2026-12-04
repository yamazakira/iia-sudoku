from __future__ import annotations

import streamlit as st

from config import INTERVALO_PADRAO_S, PASSOS_POR_ATUALIZACAO_PADRAO, TITULO
from controller.controller import Controller
from view.estilo import aplicar_estilo
from view.painel_algoritmo import painel_algoritmo
from view.painel_analise import painel_analise
from view.painel_logs import painel_logs
from view.painel_parametros import painel_controles, painel_parametros
from view.painel_sudoku import barra_lateral_sudoku, editor_manual, painel_sudoku


def obter_controller() -> Controller:
    # Recupera o controller da sessão ou cria um novo na primeira visita
    if "controller" not in st.session_state:
        st.session_state.controller = Controller()
    return st.session_state.controller


def painel_execucao(ctrl: Controller) -> None:
    # Avança o agente quando está rodando e redesenha tabuleiro e logs
    estado = ctrl.estado
    if estado.status == estado.STATUS_RODANDO:
        ctrl.avancar(st.session_state.get("passos_atualizacao", PASSOS_POR_ATUALIZACAO_PADRAO))
        if estado.status != estado.STATUS_RODANDO:
            st.rerun()
    painel_sudoku(ctrl)
    painel_logs(ctrl)


def executar_app() -> None:
    # Monta a página seguindo o layout do wireframe
    st.set_page_config(page_title=TITULO, page_icon="🧩", layout="wide")
    aplicar_estilo()
    ctrl = obter_controller()
    barra_lateral_sudoku(ctrl)
    st.title(f"🧩 {TITULO}")
    esquerda, direita = st.columns([1.1, 1], gap="large")
    with direita:
        painel_algoritmo(ctrl)
        st.divider()
        painel_parametros(ctrl)
        st.divider()
        painel_controles(ctrl)
    with esquerda:
        rodando = ctrl.estado.status == ctrl.estado.STATUS_RODANDO
        intervalo = st.session_state.get("intervalo", INTERVALO_PADRAO_S) if rodando else None
        st.fragment(run_every=intervalo)(painel_execucao)(ctrl)
        editor_manual(ctrl)
    st.divider()
    painel_analise(ctrl)
