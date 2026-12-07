from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from config import DIFICULDADES
from controller.controller import Controller
from view.estilo import cabecalho_secao, rotulo
from view.navegacao import rodape_etapa
from view.tabuleiro import html_tabuleiro

ROTULOS_MODO = {
    "gerar": "Gerar",
    "colar": "Colar texto",
    "editar": "Editar grade",
}


def pagina_mapa(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    cabecalho_secao(
        "Mapa",
        "Gere um tabuleiro por nível de dificuldade, cole uma sequência de 81 dígitos ou edite as pistas.",
    )

    col_origem, col_previa = st.columns([1, 1.05], gap="large")

    with col_origem:
        modo = st.segmented_control(
            "Modo de entrada",
            options=("gerar", "colar", "editar"),
            default="gerar",
            format_func=lambda m: ROTULOS_MODO[m],
            required=True,
            label_visibility="collapsed",
        )
        with st.container(border=True):
            if modo == "gerar":
                _bloco_gerar(ctrl)
            elif modo == "colar":
                _bloco_colar(ctrl)
            else:
                _bloco_editar(ctrl)

    with col_previa:
        tabuleiro_base = ctrl.estado.tabuleiro_original
        vazias = len(tabuleiro_base.vazias())
        pistas = 81 - vazias
        origem = rotulo(ctrl.estado.dificuldade) if ctrl.estado.dificuldade else "Personalizado"

        st.markdown(
            html_tabuleiro(ctrl.estado, mostrar_legenda=False, usar_original=True),
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="legenda"><span>Origem: <b>{origem}</b></span>'
            f"<span>·</span><span><b>{pistas}</b> pistas fixas</span>"
            f"<span>·</span><span><b>{vazias}</b> vazias</span></div>",
            unsafe_allow_html=True,
        )
        if tabuleiro_base.conflitos() > 0:
            st.warning("O tabuleiro atual possui pistas repetidas na mesma linha, coluna ou bloco.")

    rodape_etapa(paginas, avancar=("agentes", "Escolher Agente"))


def _bloco_gerar(ctrl: Controller) -> None:
    atual = ctrl.estado.dificuldade if ctrl.estado.dificuldade in DIFICULDADES else "medio"
    dificuldade = st.segmented_control(
        "Dificuldade",
        options=DIFICULDADES,
        default=atual,
        format_func=rotulo,
        required=True,
    )
    usar_semente = st.toggle("Fixar semente de geração", value=False)
    semente: int | None = None
    if usar_semente:
        semente = int(st.number_input("Semente", min_value=0, value=42, step=1))

    st.button(
        "Gerar novo mapa",
        icon=":material/refresh:",
        type="primary",
        width="stretch",
        on_click=ctrl.gerar_sudoku,
        args=(dificuldade, semente),
    )


def _bloco_colar(ctrl: Controller) -> None:
    texto = st.text_area(
        "Sequência de 81 dígitos (use 0 ou . para vazias)",
        height=100,
        placeholder="530070000600195000098000060800060003400803001700020006060000280000419005000080079",
    )
    if st.button(
        "Carregar sequência",
        icon=":material/upload:",
        type="primary",
        width="stretch",
        disabled=not texto.strip(),
    ):
        if not ctrl.carregar_texto(texto):
            st.error("Sequência inválida. Informe exatamente 81 dígitos (0-9 ou ponto).")
        else:
            st.rerun()

    with st.expander("Copiar sequência do mapa atual", expanded=False):
        st.code(ctrl.estado.tabuleiro_original.para_string(), language=None, wrap_lines=True)


def _bloco_editar(ctrl: Controller) -> None:
    grade = np.array(ctrl.estado.tabuleiro_original.grade)
    tabela = pd.DataFrame(grade, columns=[str(c + 1) for c in range(9)], index=[str(l + 1) for l in range(9)])
    configuracao = {
        col: st.column_config.NumberColumn(col, min_value=0, max_value=9, step=1, width="small")
        for col in tabela.columns
    }
    editada = st.data_editor(
        tabela,
        column_config=configuracao,
        key=f"editor_{ctrl.estado.tabuleiro_original.para_string()}",
    )
    st.caption("Use 0 para células vazias. Números entre 1 e 9 tornam-se pistas fixas.")
    col1, col2 = st.columns(2)
    col1.button(
        "Aplicar",
        icon=":material/check:",
        type="primary",
        width="stretch",
        on_click=ctrl.carregar_grade,
        args=(editada.fillna(0).astype(int).values.tolist(),),
    )
    col2.button(
        "Limpar",
        icon=":material/delete:",
        width="stretch",
        on_click=ctrl.carregar_grade,
        args=(np.zeros((9, 9), dtype=int).tolist(),),
    )
