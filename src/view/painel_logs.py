from __future__ import annotations

import html

import streamlit as st

from controller.controller import Controller
from model.state import LinhaLog
from view.estilo import CORES_LOG


def painel_logs(ctrl: Controller) -> None:
    # Desenha o resumo numérico e as abas de logs gerais e de logs em tempo real
    st.subheader("Logs / Resumo / Resultado")
    _resumo(ctrl)
    aba_logs, aba_trace = st.tabs(["📝 Logs", "⚡ Tempo real"])
    with aba_logs:
        _caixa_linhas(ctrl.estado.logs, 200)
    with aba_trace:
        _caixa_linhas(ctrl.estado.trace, 300)


def _caixa_linhas(linhas: list[LinhaLog], quantidade: int) -> None:
    # Mostra as linhas mais recentes primeiro, em uma caixa com rolagem
    if not linhas:
        st.caption("Nada registrado ainda.")
        return
    conteudo = "".join(
        f'<p class="linha-log" style="color:{CORES_LOG.get(l.nivel, CORES_LOG["info"])}">{html.escape(l.mensagem)}</p>'
        for l in reversed(linhas[-quantidade:])
    )
    st.markdown(f'<div class="caixa-log">{conteudo}</div>', unsafe_allow_html=True)


def _resumo(ctrl: Controller) -> None:
    # Mostra as métricas principais, ao vivo ou finais
    metricas = ctrl.metricas
    estado = ctrl.estado
    if metricas is None:
        st.caption("Nenhuma execução em andamento.")
        return
    executor = ctrl.executor
    tempo_real = executor.tempo_real if executor else estado.resumo_final.get("tempo_real_s", 0.0)
    tempo_agente = executor.tempo_agente if executor else estado.resumo_final.get("tempo_agente_s", 0.0)
    if metricas.eh_busca_local:
        custo_exibido = 0 if estado.resumo_final.get("sucesso") else (metricas.custo_final or 0)
        itens = [
            ("Conflitos", _numero(custo_exibido)),
            ("Iterações", _numero(metricas.iteracoes)),
            ("Avaliados", _numero(metricas.avaliados)),
            ("Escapes", _numero(metricas.reinicios)),
            ("Tempo real", _duracao(tempo_real)),
            ("CPU agente", f"{tempo_agente:.2f}s"),
        ]
    else:
        itens = [
            ("Tentativas", _numero(metricas.tentativas)),
            ("Deduções", _numero(metricas.deducoes)),
            ("Desfeitas", _numero(metricas.desfeitas)),
            ("Passos", _numero(executor.passos if executor else 0)),
            ("Tempo real", _duracao(tempo_real)),
            ("CPU agente", f"{tempo_agente:.2f}s"),
        ]
    cartoes = "".join(f'<div class="cartao"><span>{nome}</span><b>{valor}</b></div>' for nome, valor in itens)
    st.markdown(f'<div class="cartoes">{cartoes}</div>', unsafe_allow_html=True)
    if estado.resumo_final:
        if estado.resumo_final.get("sucesso"):
            st.success("Solução encontrada.")
        elif metricas.eh_busca_local and metricas.custo_final is not None:
            st.warning(f"Busca encerrada sem zerar conflitos (menor custo obtido: {metricas.custo_final}).")
        else:
            st.error("O agente terminou sem solução.")


def _numero(valor: int) -> str:
    # Formata um inteiro com ponto como separador de milhar
    return f"{valor:,}".replace(",", ".")


def _duracao(segundos: float) -> str:
    # Formata segundos como "12.3s" ou "2m 05.1s"
    if segundos < 60:
        return f"{segundos:.1f}s"
    minutos, resto = divmod(segundos, 60)
    return f"{int(minutos)}m {resto:04.1f}s"
