from __future__ import annotations

from typing import Any

import streamlit as st

from agents import AGENTES
from config import INTERVALO_PADRAO_S, INTERVALOS_S, PASSOS_POR_ATUALIZACAO_PADRAO
from controller.controller import Controller
from model.params import Parametro
from view.estilo import rotulo


def painel_parametros(ctrl: Controller) -> None:
    # Gera os campos de parâmetros a partir da lista PARAMETROS do agente selecionado
    estado = ctrl.estado
    agente = AGENTES[estado.algoritmo_selecionado]
    valores_atuais = estado.valores_parametros[agente.NOME]
    st.subheader("Parâmetros do algoritmo")
    if not agente.PARAMETROS:
        st.caption("Este algoritmo não possui parâmetros.")
        return
    novos: dict[str, Any] = dict(valores_atuais)
    colunas = st.columns(2)
    for i, spec in enumerate(agente.PARAMETROS):
        valor_atual = valores_atuais.get(spec.nome, spec.padrao)
        condicao_ok = all(novos.get(dep) in permitidos for dep, permitidos in spec.ativo_quando.items())
        with colunas[i % 2]:
            novos[spec.nome] = _campo(spec, valor_atual, agente.NOME, estado.em_execucao or not condicao_ok)
    ctrl.definir_parametros(novos)
    if estado.em_execucao:
        st.caption("Os parâmetros ficam bloqueados durante a execução. Use ⏹ Reiniciar para alterá-los.")


def _campo(spec: Parametro, valor: Any, agente: str, bloqueado: bool) -> Any:
    # Cria o widget adequado ao tipo do parâmetro e devolve o valor escolhido
    chave = f"param::{agente}::{spec.nome}"
    if spec.tipo == "bool":
        return st.toggle(spec.rotulo, value=bool(valor), key=chave, help=spec.ajuda or None, disabled=bloqueado)
    if spec.tipo == "escolha":
        return st.selectbox(spec.rotulo, spec.opcoes, index=spec.opcoes.index(valor), format_func=rotulo,
                            key=chave, help=spec.ajuda or None, disabled=bloqueado)
    if spec.tipo == "int":
        return st.number_input(spec.rotulo, value=int(valor), step=1, key=chave, help=spec.ajuda or None,
                               min_value=None if spec.minimo is None else int(spec.minimo),
                               max_value=None if spec.maximo is None else int(spec.maximo), disabled=bloqueado)
    return st.number_input(spec.rotulo, value=float(valor), key=chave, help=spec.ajuda or None, format="%.4f",
                           min_value=None if spec.minimo is None else float(spec.minimo),
                           max_value=None if spec.maximo is None else float(spec.maximo), disabled=bloqueado)


def painel_controles(ctrl: Controller) -> None:
    # Desenha os botões de execução e os ajustes de velocidade da animação
    estado = ctrl.estado
    st.subheader("Execução")
    rodando = estado.status == estado.STATUS_RODANDO
    linha1 = st.columns(3)
    linha1[0].button("▶ Executar", width="stretch", type="primary", disabled=rodando, on_click=ctrl.executar)
    linha1[1].button("⏸ Pausar", width="stretch", disabled=not rodando, on_click=ctrl.pausar)
    linha1[2].button("⏹ Reiniciar", width="stretch", disabled=estado.status == estado.STATUS_PARADO,
                     on_click=ctrl.parar)
    linha2 = st.columns([1, 1, 1])
    passos_clique = linha2[0].number_input("Passos por clique", min_value=1, max_value=10_000, value=1, step=1,
                                           key="passos_clique", label_visibility="collapsed")
    linha2[1].button(f"⏭ Avançar {passos_clique}", width="stretch", disabled=rodando,
                     on_click=ctrl.passo, args=(int(passos_clique),))
    linha2[2].button("⏩ Resolver direto", width="stretch", on_click=ctrl.resolver_direto)
    with st.expander("Velocidade da animação", expanded=False):
        st.select_slider("Intervalo entre atualizações (s)", options=INTERVALOS_S, value=INTERVALO_PADRAO_S,
                         key="intervalo")
        st.slider("Passos por atualização", min_value=1, max_value=500, value=PASSOS_POR_ATUALIZACAO_PADRAO,
                  key="passos_atualizacao")
