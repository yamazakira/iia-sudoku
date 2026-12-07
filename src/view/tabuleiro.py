from __future__ import annotations

from model.board import Posicao, Tabuleiro
from model.state import EstadoApp
from view.estilo import CORES_DESTAQUE


def html_tabuleiro(
    estado: EstadoApp,
    ultima: Posicao | None = None,
    mostrar_legenda: bool = True,
    usar_original: bool = False,
) -> str:
    grade_base = estado.tabuleiro_original.grade if usar_original else estado.grade_exibida
    destaques = {} if usar_original else estado.destaques
    celula_foco = None if usar_original else ultima

    exibido = Tabuleiro(grade_base, estado.tabuleiro_original.fixas)
    conflitos = exibido.posicoes_em_conflito()
    linhas = []
    for l in range(9):
        celulas = []
        for c in range(9):
            valor = exibido.valor(l, c)
            classes = ["fixa" if exibido.eh_fixa(l, c) else "preenchida"]
            if (l, c) in conflitos:
                classes.append("conflito")
            if celula_foco == (l, c):
                classes.append("ultima")
            fundo = CORES_DESTAQUE.get(destaques.get((l, c), ""), "#ffffff")
            texto = str(valor) if valor else ""
            celulas.append(f'<td class="{" ".join(classes)}" style="background:{fundo}">{texto}</td>')
        linhas.append("<tr>" + "".join(celulas) + "</tr>")

    legenda = ""
    modo_local = not usar_original and estado.custo_atual is not None
    if mostrar_legenda and (destaques or celula_foco is not None or modo_local):
        legenda = html_legenda(modo_local)
    return f'<div class="moldura-sudoku"><table class="sudoku">{"".join(linhas)}</table>{legenda}</div>'


def html_legenda(modo_local: bool = False) -> str:
    if modo_local:
        itens = (
            f'<span class="legenda-item"><span class="legenda-cor" style="background:{CORES_DESTAQUE["troca"]}"></span>Troca</span>'
            '<span class="legenda-item"><b style="color:#dc2626">9</b>Conflito</span>'
        )
    else:
        pares = [("tentativa", "Tentativa"), ("dedução", "Dedução"), ("retrocesso", "Retrocesso")]
        itens = "".join(
            f'<span class="legenda-item"><span class="legenda-cor" style="background:{CORES_DESTAQUE[t]}"></span>{n}</span>'
            for t, n in pares
        )
    foco = '<span class="legenda-item"><span class="legenda-foco"></span>Última célula</span>'
    return f'<div class="legenda">{itens}{foco}</div>'
