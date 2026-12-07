from __future__ import annotations

import streamlit as st

from config import TITULO
from controller.controller import Controller
from view.estilo import aplicar_estilo
from view.navegacao import cabecalho_etapas
from view.painel_algoritmo import pagina_agentes
from view.painel_analise import pagina_relatorio
from view.painel_parametros import pagina_configs
from view.painel_sudoku import pagina_mapa
from view.painel_visual import pagina_visual


def obter_controller() -> Controller:
    if "controller" not in st.session_state:
        st.session_state.controller = Controller()
    return st.session_state.controller


def executar_app() -> None:
    st.set_page_config(
        page_title=TITULO,
        page_icon=":material/grid_on:",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    aplicar_estilo()
    ctrl = obter_controller()

    paginas: dict[str, st.Page] = {}

    def etapa_mapa() -> None:
        pagina_mapa(ctrl, paginas)

    def etapa_agentes() -> None:
        pagina_agentes(ctrl, paginas)

    def etapa_configs() -> None:
        pagina_configs(ctrl, paginas)

    def etapa_visual() -> None:
        pagina_visual(ctrl, paginas)

    def etapa_relatorio() -> None:
        pagina_relatorio(ctrl, paginas)

    paginas.update(
        {
            "mapa": st.Page(etapa_mapa, title="Mapa", url_path="mapa", default=True),
            "agentes": st.Page(etapa_agentes, title="Agentes", url_path="agentes"),
            "configs": st.Page(etapa_configs, title="Configs", url_path="configs"),
            "visual": st.Page(etapa_visual, title="Visual", url_path="visual"),
            "relatorio": st.Page(etapa_relatorio, title="Relatório", url_path="relatorio"),
        }
    )

    selecionada = st.navigation(list(paginas.values()), position="hidden")
    etapa_ativa = next((chave for chave, pagina in paginas.items() if pagina == selecionada), "mapa")

    if etapa_ativa != "visual" and ctrl.estado.status == ctrl.estado.STATUS_RODANDO:
        ctrl.pausar()

    cabecalho_etapas(ctrl, etapa_ativa, paginas)
    selecionada.run()
