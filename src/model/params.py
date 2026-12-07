from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Parametro:
    nome: str
    rotulo: str
    tipo: str
    padrao: Any
    minimo: float | None = None
    maximo: float | None = None
    opcoes: tuple = ()
    ajuda: str = ""
    ativo_quando: dict[str, tuple[Any, ...]] = field(default_factory=dict)
    avancado: bool = False

    def converter(self, valor: Any) -> Any:
        if self.tipo == "escolha":
            return valor if valor in self.opcoes else self.padrao
        if self.tipo == "bool":
            if isinstance(valor, bool):
                return valor
            return str(valor).strip().lower() in ("1", "true", "sim", "s")
        try:
            convertido = int(float(valor)) if self.tipo == "int" else float(valor)
        except (TypeError, ValueError):
            return self.padrao
        if self.minimo is not None:
            convertido = max(convertido, type(convertido)(self.minimo))
        if self.maximo is not None:
            convertido = min(convertido, type(convertido)(self.maximo))
        return convertido
