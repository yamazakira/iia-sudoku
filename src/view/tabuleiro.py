from __future__ import annotations

from model.board import Posicao, Tabuleiro
from model.state import EstadoApp
from view.estilo import CORES_DESTAQUE


def html_tabuleiro(estado: EstadoApp, ultima: Posicao | None = None) -> str:
    # Monta o HTML da grade 9x9 com cores de destaque e conflitos
    exibido = Tabuleiro(estado.grade_exibida, estado.tabuleiro_original.fixas)
    conflitos = exibido.posicoes_em_conflito()
    linhas = []
    for l in range(9):
        celulas = []
        for c in range(9):
            valor = exibido.valor(l, c)
            classes = ["fixa" if exibido.eh_fixa(l, c) else "preenchida"]
            if (l, c) in conflitos:
                classes.append("conflito")
            if ultima == (l, c):
                classes.append("ultima")
            fundo = CORES_DESTAQUE.get(estado.destaques.get((l, c), ""), "#ffffff")
            texto = str(valor) if valor else ""
            celulas.append(f'<td class="{" ".join(classes)}" style="background:{fundo}">{texto}</td>')
        linhas.append("<tr>" + "".join(celulas) + "</tr>")
    modo_local = estado.custo_atual is not None
    return f'<table class="sudoku">{"".join(linhas)}</table>{html_legenda(modo_local)}'


def html_legenda(modo_local: bool = False) -> str:
    # Monta a legenda das cores usadas no tabuleiro
    if modo_local:
        partes = (
            f'<span style="background:{CORES_DESTAQUE["troca"]}"></span>Troca no passo'
            '<b style="color:#c0392b; margin:0 4px 0 10px;">9</b>Em conflito'
        )
    else:
        itens = [("tentativa", "Tentativa"), ("dedução", "Dedução"), ("retrocesso", "Retrocesso")]
        partes = "".join(f'<span style="background:{CORES_DESTAQUE[t]}"></span>{n}' for t, n in itens)
    return f'<div class="legenda">{partes}<span style="outline:2px solid #f39c12"></span>Última alteração</div>'
