from __future__ import annotations

import html

import streamlit as st

from controller.controller import Controller
from model.state import LinhaLog
from view.estilo import CORES_LOG


def painel_logs_completos(ctrl: Controller) -> None:
    aba_logs, aba_trace = st.tabs(
        [
            ":material/notes: Eventos do agente",
            ":material/terminal: Rastro passo a passo",
        ]
    )
    with aba_logs:
        caixa_linhas(ctrl.estado.logs, 250)
    with aba_trace:
        caixa_linhas(ctrl.estado.trace, 400)


def caixa_linhas(linhas: list[LinhaLog], quantidade: int) -> None:
    if not linhas:
        st.caption("Nenhum registro até o momento.")
        return
    conteudo = "".join(
        f'<p class="linha-log" style="color:{CORES_LOG.get(l.nivel, CORES_LOG["info"])}">{html.escape(l.mensagem)}</p>'
        for l in reversed(linhas[-quantidade:])
    )
    st.markdown(f'<div class="caixa-log">{conteudo}</div>', unsafe_allow_html=True)


def formatar_numero(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def formatar_duracao(segundos: float) -> str:
    if segundos < 60:
        return f"{segundos:.1f}s"
    minutos, resto = divmod(segundos, 60)
    return f"{int(minutos)}m {resto:04.1f}s"
