from __future__ import annotations

import streamlit as st

from agents import AGENTES, ALGORITMOS_PREVISTOS
from controller.controller import Controller
from view.estilo import cabecalho_secao
from view.navegacao import rodape_etapa

CATEGORIAS_ALGORITMO = {
    "Backtracking": "Busca Sistemática",
    "Busca Gananciosa": "Busca Informada",
    "Busca em Feixe": "Busca Local em Feixe",
    "Algoritmo Genético": "Meta-heurística Populacional",
}

DESCRICOES_PREVISTAS = {
    "Busca Gananciosa": "Expansão guiada pela escolha gulosa de menor custo imediato a cada passo.",
    "Algoritmo Genético": "Evolução de população de grades com cruzamento por blocos, mutação e seleção.",
}


def pagina_agentes(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    cabecalho_secao(
        "Agentes",
        "Escolha o algoritmo de resolução para o mapa selecionado.",
    )

    estado = ctrl.estado
    colunas = st.columns(2, gap="medium")

    for indice, nome in enumerate(ALGORITMOS_PREVISTOS):
        implementado = nome in AGENTES
        selecionado = nome == estado.algoritmo_selecionado
        categoria = CATEGORIAS_ALGORITMO.get(nome, "Algoritmo de Busca")
        descricao = AGENTES[nome].DESCRICAO if implementado else DESCRICOES_PREVISTAS.get(nome, "Em desenvolvimento.")

        with colunas[indice % 2]:
            with st.container(border=True):
                st.markdown(f'<span class="tag-categoria">{categoria}</span>', unsafe_allow_html=True)
                st.markdown(f"**{nome}**")
                st.caption(descricao)
                if implementado:
                    st.button(
                        "Selecionado" if selecionado else "Selecionar",
                        key=f"algoritmo_{nome}",
                        type="primary" if selecionado else "secondary",
                        icon=":material/check:" if selecionado else None,
                        width="stretch",
                        on_click=ctrl.selecionar_algoritmo,
                        args=(nome,),
                    )
                else:
                    st.markdown('<div class="tag-embreve">Disponível em breve</div>', unsafe_allow_html=True)

    rodape_etapa(
        paginas,
        voltar=("mapa", "Mapa"),
        avancar=("configs", "Configurar Parâmetros"),
    )
