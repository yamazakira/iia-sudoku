from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from config import DIFICULDADES
from controller.controller import Controller
from view.estilo import ROTULOS_STATUS, rotulo
from view.tabuleiro import html_tabuleiro


def painel_sudoku(ctrl: Controller) -> None:
    # Desenha o tabuleiro atual, o status e a barra de progresso
    estado = ctrl.estado
    preenchidas, total = ctrl.progresso
    cabecalho, status = st.columns([3, 1])
    cabecalho.subheader("Sudoku")
    status.markdown(f"**{ROTULOS_STATUS.get(estado.status, estado.status)}**")
    detalhes = f"Origem: {rotulo(estado.dificuldade) or '—'}"
    if estado.rotulo_grade:
        detalhes += f" · {estado.rotulo_grade}"
    if estado.custo_atual is not None:
        detalhes += f" · conflitos: {estado.custo_atual}"
    st.caption(detalhes)
    st.markdown(html_tabuleiro(estado, ctrl.ultima_celula), unsafe_allow_html=True)
    st.progress(preenchidas / total, text=f"{preenchidas}/{total} células preenchidas")


def barra_lateral_sudoku(ctrl: Controller) -> None:
    # Desenha na barra lateral as opções para gerar ou colar um sudoku
    bloqueado = ctrl.estado.em_execucao
    with st.sidebar:
        st.header("Obter sudoku")
        dificuldade = st.selectbox("Dificuldade", DIFICULDADES, index=1, format_func=rotulo, disabled=bloqueado)
        usar_semente = st.checkbox("Usar semente fixa", disabled=bloqueado)
        semente = st.number_input("Semente", min_value=0, value=42, step=1, disabled=bloqueado or not usar_semente)
        st.button("🎲 Gerar sudoku", width="stretch", disabled=bloqueado,
                  on_click=ctrl.gerar_sudoku, args=(dificuldade, int(semente) if usar_semente else None))
        st.divider()
        texto = st.text_area("Colar sudoku (81 dígitos, 0 ou . = vazio)", height=90, disabled=bloqueado)
        st.button("📋 Carregar texto", width="stretch", disabled=bloqueado or not texto.strip(),
                  on_click=ctrl.carregar_texto, args=(texto,))
        st.divider()
        st.caption("Sudoku atual em texto:")
        st.code(ctrl.estado.tabuleiro_original.para_string(), language=None, wrap_lines=True)


def editor_manual(ctrl: Controller) -> None:
    # Mostra uma tabela editável para inserir os números do sudoku manualmente
    bloqueado = ctrl.estado.em_execucao
    with st.expander("✏️ Editar sudoku manualmente", expanded=False):
        grade = np.array(ctrl.estado.tabuleiro_original.grade)
        tabela = pd.DataFrame(grade, columns=[str(c + 1) for c in range(9)], index=[str(l + 1) for l in range(9)])
        configuracao = {col: st.column_config.NumberColumn(col, min_value=0, max_value=9, step=1, width="small")
                        for col in tabela.columns}
        editada = st.data_editor(tabela, column_config=configuracao, disabled=bloqueado,
                                 key=f"editor_{ctrl.estado.tabuleiro_original.para_string()}")
        colunas = st.columns(2)
        colunas[0].button("Aplicar edição", width="stretch", disabled=bloqueado,
                          on_click=ctrl.carregar_grade, args=(editada.fillna(0).astype(int).values.tolist(),))
        colunas[1].button("Limpar tabuleiro", width="stretch", disabled=bloqueado,
                          on_click=ctrl.carregar_grade, args=(np.zeros((9, 9), dtype=int).tolist(),))
        st.caption("Use 0 para células vazias. Os números digitados viram pistas fixas.")
