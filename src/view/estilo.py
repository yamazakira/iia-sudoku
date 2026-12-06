import streamlit as st

CORES_DESTAQUE = {
    "tentativa": "#dbe7ff",
    "dedução": "#d9f2dd",
    "confirmada": "#c8ecce",
    "retrocesso": "#ffd9d9",
    "troca": "#fff0c2",
}

CORES_LOG = {"info": "#333333", "aviso": "#b57600", "erro": "#c0392b", "sucesso": "#1e8449"}

ROTULOS_STATUS = {
    "parado": "⏹ Parado",
    "rodando": "▶ Executando",
    "pausado": "⏸ Pausado",
    "concluido": "✔ Concluído",
}

ROTULOS_OPCOES = {
    "primeira": "Primeira vazia",
    "mrv": "MRV (menor domínio)",
    "crescente": "Crescente",
    "aleatoria": "Aleatória",
    "menos_restritivo": "Menos restritivo (LCV)",
    "deterministica": "Determinística (k melhores)",
    "roleta": "Roleta (proporcional à aptidão)",
    "torneio": "Torneio",
    "ranking": "Ranking linear",
    "boltzmann": "Boltzmann (Softmax)",
    "estocastica": "Boltzmann (Softmax)",
    "conflitos_bloco": "Troca no bloco (focada em conflitos)",
    "todos_bloco": "Troca no bloco (todos os pares)",
    "perturbar": "Perturbar feixe (escapar ótimo local)",
    "reiniciar": "Reiniciar feixe aleatoriamente",
    "nenhuma": "Nenhuma (busca pura)",
    "facil": "Fácil",
    "medio": "Médio",
    "dificil": "Difícil",
    "extremo": "Extremo",
}

CSS = """
<style>
.block-container {padding-top: 1.5rem;}
.sudoku {border-collapse: collapse; margin: 0 auto; font-family: 'Segoe UI', Arial, sans-serif;}
.sudoku td {width: 46px; height: 46px; text-align: center; font-size: 24px;
            border: 1px solid #b0b0b0; padding: 0;}
.sudoku tr:nth-child(3n) td {border-bottom: 3px solid #222;}
.sudoku tr:first-child td {border-top: 3px solid #222;}
.sudoku td:nth-child(3n) {border-right: 3px solid #222;}
.sudoku td:first-child {border-left: 3px solid #222;}
.sudoku td.fixa {color: #111; font-weight: 700;}
.sudoku td.preenchida {color: #1f5fd1;}
.sudoku td.conflito {color: #c0392b; font-weight: 700;}
.sudoku td.ultima {outline: 3px solid #f39c12; outline-offset: -3px;}
.legenda {text-align: center; font-size: 0.8rem; color: #888; margin-top: 6px;}
.legenda span {display: inline-block; width: 12px; height: 12px; margin: 0 4px 0 10px;
               vertical-align: middle; border: 1px solid #999;}
.feixe-barra {display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
              gap: 5px; margin: 8px 0 6px 0; font-size: 0.78rem; color: #888;}
.feixe-pilula {background: #eef3fc; color: #1a3d7c; border: 1px solid #c5d6f5;
               border-radius: 999px; padding: 1px 7px; font-weight: 600; font-size: 0.75rem;}
.feixe-pilula.melhor {background: #fff0c2; color: #7d5600; border-color: #e6c35c;}
.feixe-pilula.zero {background: #d9f2dd; color: #145a2a; border-color: #9be0a8;}
.linha-log {font-family: Consolas, monospace; font-size: 0.8rem !important; margin: 0 !important; line-height: 1.3;}
.cartoes {display: flex; gap: 6px; margin-bottom: 10px;}
.caixa-log {height: 220px; overflow-y: auto; border: 1px solid #e3e3e3; border-radius: 6px; padding: 6px 10px;}
.cartao {flex: 1; background: #f6f7f9; border-radius: 6px; padding: 6px 8px; min-width: 0;}
.cartao span {display: block; font-size: 0.75rem; color: #666;}
.cartao b {display: block; font-size: 1.05rem; color: #222; white-space: nowrap;}
</style>
"""


def aplicar_estilo() -> None:
    # Injeta o CSS da aplicação na página
    st.markdown(CSS, unsafe_allow_html=True)


def rotulo(opcao: object) -> str:
    # Devolve o texto amigável de uma opção de parâmetro
    return ROTULOS_OPCOES.get(str(opcao), str(opcao))
