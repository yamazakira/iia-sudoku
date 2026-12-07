# Agents Shared (`agents.shared`)

Utilitários compartilhados entre agentes de **busca local** e **busca populacional / evolutiva** (`Busca em Feixe`, `Algoritmo Genético` e `Busca Gananciosa`).

## Módulos

- **`estado_local.py`**
  - `MapaBlocos.de_tabuleiro(tabuleiro)`: pré-calcula células livres, dígitos faltantes e pares de troca em cada bloco $3\times 3$.
  - `EstadoLocal`: mantém a grade completa com blocos $3\times 3$ válidos (sem conflitos internos), `custo` (conflitos em linhas/colunas) e `aptidao` ($1 / (1 + \text{custo})$), com cálculo de vizinhança/mutação `delta_troca` e `aplicar_troca` em $\mathcal{O}(1)$.
  - `perturbar_estado(...)`: aplica trocas aleatórias em blocos (escape de ótimo local ou operador de mutação).
  - `cruzar_blocos(pai1, pai2, mapa, rng, ponto_unico=...)`: crossover trocando blocos $3\times 3$ inteiros entre dois pais sem violar pistas fixas.
  - `diversidade_populacao(estados, num_livres)`: distância média de Hamming normalizada (`0%`–`100%`) em $\mathcal{O}(m \cdot N)$.

- **`selecao.py`**
  - Suporta os métodos **`deterministica`**, **`roleta`**, **`torneio`**, **`ranking`** e **`boltzmann`**, além de **`elitismo`**.
  - `iterar_selecao(...)`: gerador preguiçoso sem reposição (ideal para Busca em Feixe filtrar estados distintos).
  - `selecionar(..., com_reposicao=True | False)`: seleção direta de `quantidade` indivíduos (use `com_reposicao=True` para seleção de pais no Algoritmo Genético e `False` para sobreviventes).
  - `parametros_selecao(...)`: devolve objetos `Parametro` prontos (com ativação condicional na UI) para reutilizar nos agentes.

## Exemplo rápido para o Algoritmo Genético

```python
from agents.shared import EstadoLocal, MapaBlocos, cruzar_blocos, perturbar_estado, selecionar

mapa = MapaBlocos.de_tabuleiro(self.tab)
populacao = [EstadoLocal.aleatorio(self.tab, mapa, self.rng) for _ in range(tam_pop)]
pais = selecionar(populacao, tam_pop, self.rng, metodo=self.params["metodo_selecao"], com_reposicao=True)
filho = cruzar_blocos(pais[0], pais[1], mapa, self.rng)
if self.rng.random() < taxa_mutacao:
    filho = perturbar_estado(filho, mapa, self.rng, min_trocas=1, max_trocas=1)
```
