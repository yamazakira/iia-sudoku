from __future__ import annotations

import html

import streamlit as st

CORES_DESTAQUE = {
    "tentativa": "#dbeafe",
    "dedução": "#dcfce7",
    "confirmada": "#bbf7d0",
    "retrocesso": "#fee2e2",
    "troca": "#fef3c7",
}

CORES_LOG = {
    "info": "var(--text-color)",
    "aviso": "#f59e0b",
    "erro": "#ef4444",
    "sucesso": "#22c55e",
}

ROTULOS_STATUS = {
    "parado": "Parado",
    "rodando": "Em execução",
    "pausado": "Pausado",
    "concluido": "Concluído",
}

CORES_STATUS = {
    "parado": "#94a3b8",
    "rodando": "#3b82f6",
    "pausado": "#f59e0b",
    "concluido": "#22c55e",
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
    "manual": "Manual",
}

CSS = """
<style>
[data-testid="collapsedControl"], [data-testid="stSidebar"] {display: none !important;}
header[data-testid="stHeader"] {background: transparent !important;}
.block-container {max-width: 1080px; padding-top: 3.75rem !important; padding-bottom: 2.5rem;}

.contexto-topo {display: flex; flex-wrap: wrap; align-items: center; gap: 8px; line-height: 1.2; margin: 0;}
.titulo-marca {font-size: 1.08rem; font-weight: 700; letter-spacing: -0.01em; color: var(--text-color);}
.chip-contexto {background: rgba(148, 163, 184, 0.14); color: var(--text-color);
                border: 1px solid rgba(148, 163, 184, 0.28); border-radius: 999px;
                padding: 3px 10px; font-size: 0.75rem; font-weight: 500; opacity: 0.9;}
p.separador-etapa {margin: 0 !important; padding: 0 2px; color: rgba(148, 163, 184, 0.75);
                   font-size: 1rem; line-height: 1; user-select: none;}
.linha-topo {border-bottom: 1px solid rgba(148, 163, 184, 0.22); margin: 0.55rem 0 1.35rem 0;}
.linha-rodape {border-top: 1px solid rgba(148, 163, 184, 0.22); margin: 1.5rem 0 0.75rem 0;}

.cabecalho-secao {margin-bottom: 1rem;}
.cabecalho-secao h2 {font-size: 1.35rem; font-weight: 650; margin: 0 0 0.2rem 0;
                     letter-spacing: -0.015em; color: var(--text-color);}
.cabecalho-secao p {font-size: 0.88rem; color: rgba(148, 163, 184, 0.95); margin: 0;}

.moldura-sudoku {display: flex; flex-direction: column; align-items: center;}
.sudoku {border-collapse: collapse; margin: 0 auto; background: #ffffff;
         font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
         box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);}
.sudoku td {width: 46px; height: 46px; text-align: center; font-size: 21px;
            font-variant-numeric: tabular-nums; border: 1px solid #cbd5e1; padding: 0;
            transition: background-color 0.12s ease;}
.sudoku tr:nth-child(3n) td {border-bottom: 2.5px solid #1e293b;}
.sudoku tr:first-child td {border-top: 2.5px solid #1e293b;}
.sudoku td:nth-child(3n) {border-right: 2.5px solid #1e293b;}
.sudoku td:first-child {border-left: 2.5px solid #1e293b;}
.sudoku td.fixa {color: #0f172a; font-weight: 700;}
.sudoku td.preenchida {color: #2563eb; font-weight: 500;}
.sudoku td.conflito {color: #dc2626; font-weight: 700; background-color: #fee2e2 !important;}
.sudoku td.ultima {box-shadow: inset 0 0 0 2.5px #475569;}

.legenda {display: flex; flex-wrap: wrap; justify-content: center; align-items: center;
          gap: 12px; font-size: 0.78rem; color: rgba(148, 163, 184, 0.95); margin-top: 8px;}
.legenda b {color: var(--text-color);}
.legenda-item {display: inline-flex; align-items: center; gap: 5px;}
.legenda-cor {display: inline-block; width: 11px; height: 11px; border-radius: 3px;
              border: 1px solid rgba(148, 163, 184, 0.45);}
.legenda-foco {display: inline-block; width: 11px; height: 11px; border-radius: 3px;
               box-shadow: inset 0 0 0 2px #64748b; background: #ffffff;}

.badge-status {display: inline-flex; align-items: center; gap: 6px;
               background: rgba(148, 163, 184, 0.12);
               border: 1px solid rgba(148, 163, 184, 0.28); border-radius: 999px; padding: 3px 11px;
               font-size: 0.78rem; font-weight: 600; color: var(--text-color);}
.badge-status i {display: inline-block; width: 7px; height: 7px; border-radius: 50%;}

.grade-cartoes {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin: 10px 0;}
.grade-cartoes.quatro {grid-template-columns: repeat(4, minmax(0, 1fr));}
.cartao {background: rgba(148, 163, 184, 0.08); border: 1px solid rgba(148, 163, 184, 0.22);
         border-radius: 8px; padding: 9px 12px; min-width: 0;}
.cartao span {display: block; font-size: 0.7rem; font-weight: 600; text-transform: uppercase;
              letter-spacing: 0.04em; color: rgba(148, 163, 184, 0.95); margin-bottom: 2px;}
.cartao b {display: block; font-size: 1.08rem; font-weight: 650; color: var(--text-color);
           font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}

.resumo-feixe {background: rgba(148, 163, 184, 0.08); border: 1px solid rgba(148, 163, 184, 0.22);
               border-radius: 8px; padding: 7px 11px; margin: 8px 0; font-size: 0.79rem;
               color: rgba(148, 163, 184, 0.95); display: flex; flex-wrap: wrap; gap: 10px; align-items: center;}
.resumo-feixe b {color: var(--text-color); font-weight: 600;}
.feixe-barra {display: flex; flex-wrap: wrap; align-items: center; gap: 5px; margin-top: 4px;}
.feixe-pilula {background: rgba(148, 163, 184, 0.14); color: var(--text-color);
               border: 1px solid rgba(148, 163, 184, 0.3); border-radius: 999px;
               padding: 1px 8px; font-weight: 500; font-size: 0.73rem;}
.feixe-pilula.melhor {background: rgba(245, 158, 11, 0.2); color: #fbbf24; border-color: rgba(245, 158, 11, 0.45);}
.feixe-pilula.zero {background: rgba(34, 197, 94, 0.2); color: #4ade80; border-color: rgba(34, 197, 94, 0.45);}

.tag-categoria {display: inline-block; background: rgba(148, 163, 184, 0.14);
                color: rgba(148, 163, 184, 0.95); border: 1px solid rgba(148, 163, 184, 0.24);
                border-radius: 4px; padding: 2px 8px; font-size: 0.69rem; font-weight: 600;
                text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px;}
.tag-embreve {display: block; background: rgba(148, 163, 184, 0.06); color: rgba(148, 163, 184, 0.75);
              border: 1px dashed rgba(148, 163, 184, 0.28); border-radius: 6px; padding: 6px 10px;
              font-size: 0.8rem; font-weight: 500; text-align: center; width: 100%; margin-top: 4px;}

.linha-log {font-family: 'JetBrains Mono', Consolas, monospace; font-size: 0.78rem !important;
            margin: 0 !important; line-height: 1.4;}
.caixa-log {max-height: 240px; overflow-y: auto; background: rgba(148, 163, 184, 0.06);
            border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 8px; padding: 8px 12px;}
</style>
"""


def aplicar_estilo() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def rotulo(opcao: object) -> str:
    return ROTULOS_OPCOES.get(str(opcao), str(opcao))


def cabecalho_secao(titulo: str, subtitulo: str = "") -> None:
    desc = f"<p>{html.escape(subtitulo)}</p>" if subtitulo else ""
    st.markdown(f'<div class="cabecalho-secao"><h2>{html.escape(titulo)}</h2>{desc}</div>', unsafe_allow_html=True)


def html_badge_status(status: str) -> str:
    cor = CORES_STATUS.get(status, "#94a3b8")
    texto = html.escape(ROTULOS_STATUS.get(status, status))
    return f'<span class="badge-status"><i style="background:{cor}"></i>{texto}</span>'
