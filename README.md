# IIA Sudoku: Agente Solucionador de Sudoku

Projeto final da disciplina de Introdução à Inteligência Artificial (UFRN). É uma aplicação em Streamlit que resolve sudokus com diferentes agentes de busca e mostra, passo a passo, como cada um chega (ou não) à solução.

## 1. O problema

O sudoku é uma grade 9×9 com 81 células, cada uma com domínio {1..9}. A regra é que nenhum número se repita em uma linha, coluna ou bloco 3×3, o que dá 27 restrições do tipo *all-different*. Por isso ele é um **problema de satisfação de restrições (CSP)**.

O ambiente é determinístico, estático e totalmente observável. O objetivo do projeto é **comparar agentes de busca** quanto à taxa de sucesso, ao custo de busca (tentativas, retrocessos, iterações) e ao tempo de execução, em diferentes dificuldades.

## 2. Implementações

### Agentes

| Agente | Abordagem | Principais parâmetros |
|---|---|---|
| **Backtracking** | Busca em profundidade com retrocesso, inspirada no DPLL: deduz o que é obrigatório e só chuta quando não há dedução possível. | Escolha da célula (primeira vazia / MRV), ordem dos valores (crescente / aleatória / LCV), verificação antecipada, propagação unitária, valor único na unidade |
| **Busca Gananciosa** | Subida de encosta em estados completos: troca duas células da mesma linha sempre que isso reduz os conflitos, aceita movimentos laterais e reinicia quando trava. | Escolha do vizinho (mais íngreme / primeira melhora), movimentos laterais, máx. de reinícios |
| **Busca em Feixe** | Mantém *k* grades completas (blocos 3×3 sempre válidos) e, a cada iteração, gera vizinhos por troca dentro dos blocos e seleciona os *k* próximos estados. | Largura do feixe, método de seleção (determinística, roleta, torneio, ranking, Boltzmann), elitismo, temperatura, ação ao estagnar |
| **Algoritmo Genético** | Baseado no Sudoku-GA (Gerges, Zouein & Azar, 2018): população de grades com blocos 3×3 válidos e penalidade igual ao número de conflitos. A cada geração, seleciona pais por torneio, cruza bloco a bloco, aplica mutação por troca dentro de um bloco e mantém o melhor indivíduo (elitismo). Quando a população estagna, aplica o *Expurgo*: cruza todos com o melhor indivíduo para escapar de ótimos locais. | Tamanho da população, torneio (K), mutação do filho e dos pais, gerações até o expurgo, máx. de iterações |

Todo agente herda de `Agente` e implementa `resolver()` como um **gerador de eventos** (tentativa, dedução, retrocesso, nova grade, log, fim). Com isso, a mesma implementação serve para a animação passo a passo, a execução contínua e a resolução direta.

### Aplicação

- **Geração de sudokus** com solução única em quatro dificuldades (fácil, médio, difícil e extremo), com semente opcional para reproduzir os mesmos mapas. Também é possível colar ou editar um sudoku manualmente.
- **Execução controlável:** executar, pausar, avançar passo a passo, resolver direto e ajustar a velocidade.
- **Métricas:** tentativas, deduções, retrocessos, iterações e custo, além do tempo de CPU do agente e do tempo real. Há também um timeout de 60 s.
- **Relatório:** gráficos de convergência, mapas de calor por célula, histórico comparativo das execuções (com exportação em CSV) e logs.

## 3. Estrutura de arquivos

Arquitetura inspirada no MVC:

```
iia-sudoku/
├── requirements.txt
├── imgs/                      # capturas de tela usadas neste README
└── src/
    ├── main.py                # ponto de entrada (inicia o Streamlit)
    ├── config.py              # constantes: timeout, dificuldades, velocidades
    ├── model/                 # MODEL: dados e regras
    │   ├── board.py           #   Tabuleiro: candidatos, conflitos, validação
    │   ├── events.py          #   eventos emitidos pelos agentes
    │   ├── params.py          #   descrição dos parâmetros de cada agente
    │   └── state.py           #   estado da aplicação exibido na tela
    ├── agents/                # um arquivo por algoritmo
    │   ├── base.py            #   classe base Agente
    │   ├── backtracking.py
    │   ├── busca_local.py     #   Busca Gananciosa
    │   ├── busca_em_feixe.py
    │   ├── algoritmo_genetico.py
    │   └── shared/            #   estado por blocos, crossover, mutação e seleção
    ├── controller/            # CONTROLLER
    │   ├── controller.py      #   ações da interface e aplicação dos eventos
    │   └── executor.py        #   consome os passos do agente, mede tempo, timeout
    ├── data/
    │   └── gerar_sudoku.py    # gerador de sudokus com solução única
    ├── metrics/
    │   └── observador.py      # coleta métricas a partir dos eventos
    └── view/                  # VIEW (Streamlit)
        ├── app.py             #   páginas: Mapa › Agentes › Configs › Visual › Relatório
        ├── painel_*.py        #   uma página/painel por etapa
        ├── tabuleiro.py       #   desenho da grade
        └── graficos.py        #   gráficos em matplotlib
```

**Para executar:**

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run src/main.py
```

## 4. O programa

O uso segue cinco etapas: **Mapa** (gerar ou inserir o sudoku), **Agentes** (escolher o algoritmo), **Configs** (ajustar os parâmetros), **Visual** (executar) e **Relatório** (analisar os resultados).

### Visual

![Tela Visual](imgs/iiaSudokuVisual.png)

Tela de execução do agente:

- **Barra superior:** controles para pausar, avançar um passo, resolver direto, reiniciar e ajustar a velocidade da animação.
- **Tabuleiro:** é preenchido em tempo real. Números em **negrito** são as pistas originais. As cores indicam a ação do agente em cada célula: **azul** para tentativa (chute), **verde** para dedução e **vermelho** para retrocesso. O contorno marca a última célula alterada.
- **Lado direito:** o status e os contadores ao vivo (tentativas, deduções, retrocessos e tempo de CPU / tempo real).
- **Passos recentes:** cada alteração no tabuleiro, numerada, da mais recente para a mais antiga.

### Relatório

![Tela Relatório](imgs/iiaSudokuRelat%C3%B3rio.png)

Análise da execução concluída:

- **Cartões do topo:** o resultado (resolvido ou não), as tentativas, o tempo de CPU (tempo de processamento do agente, que serve para comparar algoritmos) e o tempo real (inclui a animação).
- **Configuração:** logo abaixo, a configuração exata usada na execução.
- **Abas:** **Convergência** (evolução do preenchimento ou dos conflitos), **Mapa de calor** (onde o agente mais tentou e retrocedeu), **Histórico** e **Logs**.
- **Histórico:** é o que aparece na imagem. A tabela lista todas as execuções da sessão para comparar agentes e configurações no mesmo mapa, e o gráfico de barras (em escala logarítmica) compara tentativas, deduções e retrocessos.

## Referências

- Gerges, F.; Zouein, G.; Azar, D. *Genetic Algorithms with Local Optima Handling to Solve Sudoku Puzzles*. Proceedings of the 2018 International Conference on Computing and Artificial Intelligence (ICCAI), 2018.
- Russell, S.; Norvig, P. *Artificial Intelligence: A Modern Approach*. 4ª ed. Pearson, 2020.
- Repositório [*Sudoku*](https://github.com/MorvanZhou/sudoku) de Morvan Zhou
