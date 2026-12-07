# Trabalho 7 – Implementação de Algoritmos de Busca em Sistemas P2P

**Disciplina:** Computação Distribuída  
**Professor:** Nabor C. Mendonça  
**Instituição:** Universidade de Fortaleza (UNIFOR) – Ciência da Computação  
**Aluno:** Alípio Fernando Gonçalves Rollo Júnior (Matrícula: 2320422/3)

---

## 1. Visão Geral do Projeto

Este repositório apresenta um **simulador de buscas em redes Peer-to-Peer (P2P) não estruturadas** desenvolvido em Python. O sistema constrói em memória a topologia definida por um arquivo externo de configuração em **JSON**, valida todas as restrições estruturais do grafo, executa quatro algoritmos de busca com controle de **TTL (Time to Live)** e fornece rastro textual detalhado, visualização estática, animação em tempo real e bateria automatizada de experimentos comparativos.

### Funcionalidades Implementadas
- **Carregamento dinâmico de topologias (JSON):** Permite alternar entre diferentes configurações de rede (como 12 ou 15 nós) sem alterar o código do simulador.
- **Modelo em memória fiel à especificação:** Cada nó possui identificador único (`n1`, `n2`, ...), lista bidirecional de vizinhos, conjunto próprio de recursos exclusivos (`r1`, `r2`, ...) e cache local (`recurso -> nó detentor`).
- **Validação rigorosa da topologia:** Bloqueia automaticamente configurações inconsistentes antes de permitir qualquer busca:
  - Verifica se a rede é **totalmente conectada** (sem nós ou grupos isolados, via busca em largura manual).
  - Confirma se o número de vizinhos de cada nó respeita `min_neighbors` e `max_neighbors`.
  - Garante que não existam nós sem recursos nem recursos duplicados em nós diferentes.
  - Rejeita auto-arestas (um nó ligado a si mesmo), arestas duplicadas ou referências a nós inexistentes.
- **Quatro algoritmos de busca com TTL > 0:**
  - `flooding`: Simula o paralelismo do protocolo por meio de **rodadas discretas (ondas de TTL)**, garantindo propagação simultânea por nível e descartando cópias duplicadas em nós já alcançados.
  - `random_walk`: Encaminha a consulta a um único vizinho escolhido aleatoriamente por salto (evitando retorno imediato ao remetente anterior) até localizar o recurso ou esgotar o TTL.
  - `informed_flooding` e `informed_random_walk`: Variantes com **cache local**; ao localizar o recurso (ou encontrá-lo via cache de um nó intermediário), a resposta retorna pelo caminho inverso atualizando a cache de todos os nós percorridos.
- **Rastro textual e visualização animada:** Exibe cada salto/rodada com o TTL restante (destacando o ponto exato em que o TTL chega a zero), contabiliza o total de mensagens trocadas e nós envolvidos, e anima o percurso na rede com `NetworkX` e `Matplotlib`.

---

## 2. Formato do Arquivo de Entrada

As topologias ficam na pasta `topologias/` (`rede_12_nos.json`, `rede_15_nos.json` e `rede_invalida_exemplo.json`):

```json
{
  "num_nodes": 12,
  "min_neighbors": 2,
  "max_neighbors": 4,
  "resources": {
    "n1": ["r1", "r2"],
    "n2": ["r3", "r4"]
  },
  "edges": [
    ["n1", "n2"],
    ["n2", "n3"]
  ]
}
```

---

## 3. Resultados dos Experimentos Comparativos

Os experimentos foram executados de forma automatizada pelo script `experimentos.py`, gerando os dados brutos em `resultados/` e os gráficos em `graficos/`.

### 3.1 Comparativo dos 4 Algoritmos em Diferentes Topologias (Carga de 20 Buscas)

Foram executadas 20 buscas sequenciais sobre um conjunto de recursos recorrentes (permitindo avaliar o impacto da cache) na rede de **12 nós (TTL = 12)** e na rede de **15 nós (TTL = 15)**. Para os algoritmos probabilísticos (`random_walk` e `informed_random_walk`), os valores representam a média de 20 repetições completas da carga.

| Topologia | Algoritmo | Total de Mensagens (20 buscas) | Média/Busca | Nós Envolvidos (Média) | Taxa de Sucesso | Cache Hits (Média) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **12 nós** | `flooding` | 215.00 | 10.75 | 8.65 | 100.0% | 0.0 |
| **12 nós** | `informed_flooding` | 121.00 | 6.05 | 5.55 | 100.0% | 10.0 |
| **12 nós** | `random_walk` | 194.90 | 9.75 | 5.81 | 77.2% | 0.0 |
| **12 nós** | `informed_random_walk` | 102.00 | 5.10 | 3.45 | 91.5% | 10.1 |
| **15 nós** | `flooding` | 296.00 | 14.80 | 10.40 | 100.0% | 0.0 |
| **15 nós** | `informed_flooding` | 74.00 | 3.70 | 3.35 | 100.0% | 15.0 |
| **15 nós** | `random_walk` | 281.95 | 14.10 | 8.04 | 73.2% | 0.0 |
| **15 nós** | `informed_random_walk` | 109.55 | 5.48 | 3.77 | 87.8% | 12.6 |

![Comparativo de Mensagens por Algoritmo e Topologia](graficos/comparativo_algoritmos_topologias.png)

---

### 3.2 Não Determinismo do Random Walk (100 Execuções)

Para evidenciar o comportamento probabilístico do `random_walk`, a mesma consulta (`n1` buscando `r15` com `TTL = 15` na rede de 12 nós) foi executada **100 vezes** e comparada com o custo fixo do `flooding`:

| Métrica | Valor |
| :--- | :---: |
| **Mínimo de Mensagens (Random Walk)** | 4 |
| **Média de Mensagens (Random Walk)** | 13.53 |
| **Máximo de Mensagens (Random Walk)** | 30 |
| **Desvio Padrão (Random Walk)** | 7.74 |
| **Taxa de Sucesso (Random Walk)** | 89.0% |
| **Referência Determinística (Flooding)** | 16 mensagens (100.0% de sucesso) |

![Não Determinismo do Random Walk em 100 Execuções](graficos/random_walk_100_execucoes.png)

---

### 3.3 Impacto do TTL (Flooding vs. Random Walk)

Avaliação da variação do TTL de `1` a `10` na rede de 15 nós (`n1` buscando `r19`), comparando o `flooding` determinístico com a média de 50 execuções do `random_walk`:

| TTL Inicial | Flooding (Mensagens) | Flooding (Sucesso) | Random Walk (Média Msgs) | Random Walk (Sucesso) |
| :---: | :---: | :---: | :---: | :---: |
| **1** | 4 | 0.0% | 1.00 | 0.0% |
| **2** | 14 | 100.0% | 2.32 | 16.0% |
| **3** | 14 | 100.0% | 3.40 | 24.0% |
| **4** | 14 | 100.0% | 4.32 | 28.0% |
| **5** | 14 | 100.0% | 5.24 | 32.0% |
| **6** | 14 | 100.0% | 6.28 | 38.0% |
| **8** | 14 | 100.0% | 8.08 | 46.0% |
| **10** | 14 | 100.0% | 10.04 | 56.0% |

![Impacto do TTL - Flooding vs Random Walk](graficos/impacto_ttl_flooding_vs_rw.png)

---

## 4. Análise Crítica dos Resultados

1. **Trade-off clássico entre Flooding e Random Walk:** O `flooding` garantiu **100% de taxa de sucesso** assim que o TTL atingiu a distância mínima até o recurso (TTL = 2 na rede de 15 nós), porém ao custo de inundar grande parte da rede (média de 10.75 a 14.80 mensagens por busca). O `random_walk` gerou menos tráfego por salto, mas apresentou taxa de sucesso significativamente menor sob TTL limitado (77.2% em 12 nós e 73.2% em 15 nós) porque pode revisitar regiões do grafo sem alcançar o destino antes do TTL zerar.
2. **Impacto decisivo da busca informada (Cache):** A inclusão de cache local reduziu drasticamente o tráfego em ambas as estratégias. Na rede de 12 nós, o `informed_flooding` reduziu o total de mensagens de **215 para 121** (-43.7%), enquanto na rede de 15 nós a redução foi ainda mais expressiva: de **296 para 74 mensagens** (-75.0%), mantendo 100% de sucesso. No `informed_random_walk`, além da queda acentuada de mensagens (de 194.9 para 102.0 em 12 nós e de 281.95 para 109.55 em 15 nós), a cache também elevou a taxa de sucesso em cerca de 14 pontos percentuais, pois os nós intermediários passam a responder mais perto da origem.
3. **Variabilidade do Random Walk:** Nas 100 execuções da mesma consulta, o `random_walk` variou de um melhor caso de apenas **4 mensagens** (muito abaixo das 16 do `flooding`) até um pior caso de **30 mensagens** (quase o dobro do `flooding`), com desvio padrão de **7.74** e 11% de falhas por esgotamento de TTL. Isso comprova empiricamente a imprevisibilidade da abordagem aleatória pura.

---

## 5. Estrutura do Repositório e Execução

```text
trabalho7-p2p/
├── p2p_network.py
├── search_engine.py
├── visualizer.py
├── main.py
├── experimentos.py
├── topologias/
│   ├── rede_12_nos.json
│   ├── rede_15_nos.json
│   └── rede_invalida_exemplo.json
├── resultados/
│   ├── resumo_algoritmos.csv
│   └── random_walk_100.csv
└── graficos/
    ├── comparativo_algoritmos_topologias.png
    ├── random_walk_100_execucoes.png
    └── impacto_ttl_flooding_vs_rw.png
```

### Instalação e Execução

```powershell
python3 -m pip install networkx matplotlib numpy
```

**Para executar a demonstração interativa (validação, rastro textual e animação em tempo real):**
```powershell
python3 main.py
```

**Para reproduzir todos os experimentos e regerar os CSVs e gráficos:**
```powershell
python3 experimentos.py
```