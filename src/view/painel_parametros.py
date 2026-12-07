from __future__ import annotations

from typing import Any

import streamlit as st

from agents import AGENTES
from controller.controller import Controller
from model.params import Parametro
from view.estilo import cabecalho_secao, rotulo
from view.navegacao import rodape_etapa

PARAMETROS_AVANCADOS = {"semente", "max_passos", "max_iteracoes", "intervalo_estatisticas"}


def pagina_configs(ctrl: Controller, paginas: dict[str, st.Page]) -> None:
    estado = ctrl.estado
    agente = AGENTES[estado.algoritmo_selecionado]
    valores_atuais = estado.valores_parametros.setdefault(agente.NOME, agente.parametros_padrao())

    cabecalho_secao(
        "Configurações",
        f"Ajuste os parâmetros de {agente.NOME}. Opções que não se aplicam ao método atual ficam ocultas.",
    )

    if not agente.PARAMETROS:
        st.info("Este algoritmo não possui parâmetros configuráveis.")
        rodape_etapa(paginas, voltar=("agentes", "Agentes"), avancar=("visual", "Ir para Visual"))
        return

    novos: dict[str, Any] = dict(valores_atuais)
    principais = [s for s in agente.PARAMETROS if not _eh_avancado(s)]
    avancados = [s for s in agente.PARAMETROS if _eh_avancado(s)]

    if principais:
        with st.container(border=True):
            _renderizar_grade_parametros(principais, valores_atuais, novos, agente.NOME)

    if avancados:
        with st.expander("Ajustes avançados", expanded=False, icon=":material/settings:"):
            _renderizar_grade_parametros(avancados, valores_atuais, novos, agente.NOME)

    with st.container(horizontal=True, horizontal_alignment="right"):
        st.button(
            "Restaurar padrões",
            icon=":material/restart_alt:",
            type="tertiary",
            on_click=_restaurar_padroes,
            args=(ctrl, agente.NOME),
        )

    ctrl.definir_parametros(novos)
    rodape_etapa(
        paginas,
        voltar=("agentes", "Agentes"),
        avancar=("visual", "Ir para Visual"),
    )


def _eh_avancado(spec: Parametro) -> bool:
    return spec.avancado or spec.nome in PARAMETROS_AVANCADOS


def _condicao_satisfeita(spec: Parametro, valores: dict[str, Any]) -> bool:
    return all(valores.get(dep) in permitidos for dep, permitidos in spec.ativo_quando.items())


def _renderizar_grade_parametros(
    specs: list[Parametro],
    valores_atuais: dict[str, Any],
    novos: dict[str, Any],
    nome_agente: str,
) -> None:
    colunas = st.columns(2, gap="medium")
    indice_visivel = 0
    for spec in specs:
        if not _condicao_satisfeita(spec, novos):
            continue
        valor_atual = valores_atuais.get(spec.nome, spec.padrao)
        with colunas[indice_visivel % 2]:
            novos[spec.nome] = _campo(spec, valor_atual, nome_agente)
        indice_visivel += 1


def _campo(spec: Parametro, valor: Any, agente: str) -> Any:
    chave = f"param::{agente}::{spec.nome}"
    if spec.tipo == "bool":
        return st.toggle(spec.rotulo, value=bool(valor), key=chave, help=spec.ajuda or None)
    if spec.tipo == "escolha":
        indice = spec.opcoes.index(valor) if valor in spec.opcoes else 0
        return st.selectbox(
            spec.rotulo,
            spec.opcoes,
            index=indice,
            format_func=rotulo,
            key=chave,
            help=spec.ajuda or None,
        )
    if spec.tipo == "int":
        return st.number_input(
            spec.rotulo,
            value=int(valor),
            step=1,
            key=chave,
            help=spec.ajuda or None,
            min_value=None if spec.minimo is None else int(spec.minimo),
            max_value=None if spec.maximo is None else int(spec.maximo),
        )
    return st.number_input(
        spec.rotulo,
        value=float(valor),
        step=0.05,
        format="%.2f",
        key=chave,
        help=spec.ajuda or None,
        min_value=None if spec.minimo is None else float(spec.minimo),
        max_value=None if spec.maximo is None else float(spec.maximo),
    )


def _restaurar_padroes(ctrl: Controller, nome_agente: str) -> None:
    ctrl.restaurar_parametros_padrao()
    prefixo = f"param::{nome_agente}::"
    for chave in [k for k in st.session_state if str(k).startswith(prefixo)]:
        del st.session_state[chave]
