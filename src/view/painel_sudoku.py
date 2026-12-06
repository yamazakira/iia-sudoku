from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from config import DIFICULDADES
from controller.controller import Controller
from model.board import Tabuleiro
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

    if estado.custo_atual is not None:
        _barra_feixe(estado.estatisticas)
        exibido = Tabuleiro(estado.grade_exibida, estado.tabuleiro_original.fixas)
        sem_conflito = total - len(exibido.posicoes_em_conflito())
        st.progress(
            sem_conflito / total,
            text=f"{sem_conflito}/{total} células sem conflito · conflitos ativos: {estado.custo_atual}",
        )
    else:
        st.progress(preenchidas / total, text=f"{preenchidas}/{total} células preenchidas")


def _barra_feixe(estatisticas: dict) -> None:
    custos = estatisticas.get("custos_feixe")
    if not custos:
        return
    k_total = estatisticas.get("largura_feixe", len(custos))
    diversidade = estatisticas.get("diversidade")
    pilulas = []
    for idx, c in enumerate(custos[:12]):
        classe = "zero" if c == 0 else ("melhor" if idx == 0 else "")
        pilulas.append(f'<span class="feixe-pilula {classe}">#{idx + 1}: {c}</span>')
    if k_total > 12:
        pilulas.append(f"<span>+{k_total - 12} estados</span>")
    info_div = f" · diversidade: <b>{diversidade:.1f}%</b>" if diversidade is not None and k_total > 1 else ""
    st.markdown(
        f'<div class="feixe-barra"><span>Feixe (k={k_total}):</span>{"".join(pilulas)}{info_div}</div>',
        unsafe_allow_html=True,
    )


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
