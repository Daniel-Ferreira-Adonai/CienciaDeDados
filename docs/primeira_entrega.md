# Primeira entrega técnica

## Objetivo

Preparar uma base sólida para classificar a gravidade de acidentes rodoviários da PRF a partir de circunstâncias conhecidas no momento da ocorrência. O alvo é a classificação publicada pela PRF em três categorias (Sem Vítimas, Com Vítimas Feridas, Com Vítimas Fatais); além da classe prevista, os modelos também expõem a probabilidade de cada uma das três classes (`predict_proba`), conforme orientação da professora.

## O que foi implementado

1. **Aquisição reproduzível:** o CSV é mantido localmente em `data/raw/` e o repositório registra apenas a fonte e o nome esperado do arquivo.
2. **Validação:** o pipeline verifica as colunas mínimas, padroniza textos e registra duplicidades, ausências, período e distribuição das classes.
3. **Controle de leakage:** as colunas de desfecho (`mortos`, `feridos`, `feridos_graves`, `feridos_leves`, `ilesos`, `ignorados`) só são usadas para preencher a classe de um único registro sem classificação publicada; a tabela de modelagem não as contém.
4. **Pré-processamento:** `horario` vira `hora`; `tracado_via` é decomposta em 12 colunas binárias (uma por característica da via), pois chegava com 432 combinações distintas e sensíveis à ordem dos termos. Categóricas de baixa cardinalidade recebem imputação pela moda e one-hot; `causa_acidente` (69 categorias) e `br` (110 categorias) recebem imputação pela moda e codificação pela média do alvo (TargetEncoder). Numéricas recebem imputação pela mediana e padronização.
5. **EDA:** gráficos da distribuição das classes, valores ausentes, distribuições numéricas, correlação entre atributos numéricos, composição de classes por tipo de acidente e por fase do dia (`scripts/run_eda.py`).
6. **Referência experimental:** uma regressão logística (com `class_weight="balanced"` para compensar o desbalanceamento das classes) cria a primeira baseline, usando divisão treino/teste estratificada (80/20) para preservar a proporção das três classes.
7. **Algoritmos individuais:** Árvore de Decisão, k-NN (apenas números ímpares de vizinhos, para nunca empatar a votação) e Rede Neural (MLP) comparados à baseline com busca de hiperparâmetros (`scripts/run_individual_algorithms.py`), ver "Algoritmos individuais" abaixo.
8. **Comitês homogêneos, heterogêneos e de stacking:** Random Forest, Gradient Boosting, um `VotingClassifier` (votação soft, 4 algoritmos individuais, 2 estratégias de peso) e um `StackingClassifier` (2 variações: com e sem passthrough das features originais) formalizados e comparados a tudo o que veio antes (`scripts/run_committees.py`), ver "Comitês homogêneos, heterogêneos e de stacking" abaixo.

## Diagnóstico observado na base atual

- 33.694 acidentes e 30 colunas; um único registro sem classificação publicada teve a classe derivada dos desfechos (`mortos`/`feridos`).
- Período de 01/01/2026 a 31/07/2026.
- Distribuição das classes: Com Vítimas Feridas 77,26% (26.032), Sem Vítimas 15,42% (5.195), Com Vítimas Fatais 7,32% (2.467) - desbalanceamento relevante, por isso `class_weight="balanced"` nos modelos que suportam o parâmetro e F1 macro como métrica de seleção de hiperparâmetros em todos.
- Não foram encontrados IDs duplicados.
- Ausências principais: `uop` (3.119), `delegacia` (3.111) e `regional` (3.105); nenhuma dessas colunas entra na modelagem.

Os números acima são reproduzidos automaticamente em `results/metrics/data_profile.json`; não devem ser tratados como resultados definitivos antes das validações posteriores e dos experimentos exigidos pela disciplina.

## Ponto de validação do escopo acadêmico

O roteiro anexado ao trabalho menciona a utilização de dados da SSPDS-CE/IBGE. A base escolhida pela equipe e o README original do repositório apontam para dados abertos da PRF. Essa diferença precisa ser confirmada com a professora antes da versão final do artigo; tecnicamente, o pipeline já está desacoplado da fonte e pode receber uma base compatível mediante atualização do esquema e da documentação.

## Baseline atual

Na divisão treino/teste estratificada 80/20 (random_state=42), a regressão logística obteve acurácia de 0,579, acurácia balanceada de 0,602 e F1 macro de 0,480 no conjunto de teste. A matriz de confusão (`results/metrics/baseline_confusion_matrix.csv`) mostra que a classe majoritária (Com Vítimas Feridas) domina os acertos, enquanto Sem Vítimas e Com Vítimas Fatais são mais confundidas entre si e com a classe majoritária - esperado dado o desbalanceamento. Além da classe prevista, `results/metrics/baseline_predicoes.csv` traz, para cada registro de teste, a probabilidade de cada uma das três classes (`predict_proba`), que é o que a professora pediu para expor em vez de só a classe vencedora. Mantivemos a regressão logística como baseline por ser simples e interpretável; Random Forest, Gradient Boosting, o comitê heterogêneo e o comitê de stacking foram formalizados nas seções abaixo. Esses números são apenas referência inicial, não uma conclusão sobre o melhor modelo.

## Algoritmos individuais

Comparamos quatro algoritmos individuais (um único estimador, sem comitê) na mesma divisão 80/20 da baseline, cada um com busca de hiperparâmetros por `GridSearchCV` (3 folds, otimizando F1 macro) sobre o conjunto de treino (`scripts/run_individual_algorithms.py`, função `evaluate_individual_algorithms` em `src/modeling.py`):

| Algoritmo | Hiperparâmetros escolhidos | Acurácia (teste) | F1 macro (teste) |
|---|---|---:|---:|
| Árvore de Decisão | `max_depth=6`, `min_samples_leaf=5` | 0,668 | 0,501 |
| Regressão Logística (baseline) | - | 0,579 | 0,480 |
| Rede Neural (MLP) | `hidden_layer_sizes=(32,)`, `alpha=0,001` | 0,797 | 0,459 |
| k-NN | `n_neighbors=11`, `weights=distance` | 0,777 | 0,394 |

A Árvore de Decisão foi o melhor algoritmo individual por F1 macro, superando a própria baseline, mesmo com acurácia simples menor que MLP e k-NN - sinal de que esses dois acertam muito a classe majoritária (Com Vítimas Feridas) mas falham nas minoritárias, inflando a acurácia sem inflar o F1 macro. k-NN foi o pior em F1 macro, provavelmente por sofrer mais com a alta dimensionalidade gerada pelo one-hot encoding das variáveis categóricas de baixa cardinalidade. Ver gráfico `results/figures/comparacao_algoritmos_individuais.png` e números completos em `results/metrics/individual_algorithms.json`.

## Comitês homogêneos, heterogêneos e de stacking

Formalizamos dois comitês homogêneos (Random Forest e Gradient Boosting, ambos com busca de hiperparâmetros por `GridSearchCV`), um comitê heterogêneo (`VotingClassifier` com votação soft combinando os quatro algoritmos individuais, com duas estratégias de peso) e um comitê de stacking (`StackingClassifier` com os mesmos quatro algoritmos como base e uma regressão logística como meta-modelo, testando passthrough das features originais ou não), na mesma divisão 80/20 (`scripts/run_committees.py`, funções `evaluate_homogeneous_committees`, `evaluate_heterogeneous_committee` e `evaluate_stacking_committee` em `src/modeling.py`):

| Modelo | Grupo | Acurácia (teste) | F1 macro (teste) |
|---|---|---:|---:|
| Random Forest | Comitê homogêneo | 0,763 | 0,557 |
| Comitê Heterogêneo (pesos por F1 macro) | Comitê heterogêneo | 0,777 | 0,548 |
| Comitê Heterogêneo (pesos iguais) | Comitê heterogêneo | 0,782 | 0,542 |
| Árvore de Decisão | Individual | 0,668 | 0,501 |
| Comitê Stacking (sem passthrough) | Comitê stacking | 0,601 | 0,493 |
| Comitê Stacking (com passthrough) | Comitê stacking | 0,591 | 0,487 |
| Regressão Logística (baseline) | Individual | 0,579 | 0,480 |
| Gradient Boosting | Comitê homogêneo | 0,800 | 0,478 |
| Rede Neural (MLP) | Individual | 0,797 | 0,459 |
| k-NN | Individual | 0,777 | 0,394 |

**Random Forest é o melhor modelo entre todos os avaliados até aqui** (F1 macro 0,557) e, comparado à Árvore de Decisão individual (mesma família), confirma que o comitê homogêneo melhora sobre um único estimador (F1 macro 0,501 → 0,557). O comitê de stacking, apesar de ser a técnica mais sofisticada testada, não superou nem o comitê homogêneo nem o heterogêneo nesta base: o meta-modelo (regressão logística) parece não estar aprendendo a combinar as probabilidades dos quatro algoritmos-base melhor do que uma média ponderada simples faria, e dar a ele acesso também às features originais (passthrough) piorou ligeiramente o resultado, sugerindo que a camada extra de parâmetros não teve dados suficientes para superar o ruído das classes minoritárias. `results/metrics/melhor_modelo_predicoes.csv` traz a probabilidade de cada classe para o modelo vencedor (Random Forest) no conjunto de teste - a mesma demonstração de `predict_proba` da baseline, agora para o melhor modelo entre os dez comparados. Ver gráfico `results/figures/comparacao_geral_modelos.png` e números completos em `results/metrics/homogeneous_committees.json`, `heterogeneous_committee.json` e `stacking_committee.json`.

## Decisões e limites

- O recorte disponível atualmente é de 2026, até julho. Se a equipe incorporar outros anos, o período e a distribuição precisam ser regenerados.
- A classificação publicada (`classificacao_acidente`) é a fonte do alvo; só recorremos aos desfechos (`mortos`, `feridos`) para preencher a classe de registros sem rótulo publicado (um único caso na base atual), nunca como entrada do modelo.
- Todas as classes de gravidade entraram na modelagem, mas o desbalanceamento (77%/15%/7%) faz a acurácia simples favorecer modelos que apenas acertam a classe majoritária; por isso usamos F1 macro (e não acurácia) para escolher hiperparâmetros e comparar modelos.
- A baseline não representa a solução final; serviu de referência fixa para comparar algoritmos individuais e comitês sob a mesma divisão e as mesmas métricas.
- Cada modelo foi treinado uma única vez com random_state=42; a variabilidade entre sementes aleatórias diferentes não foi medida.
- O stacking teve desempenho pior que o esperado nesta base; vale testar outro meta-modelo (ex.: árvore rasa em vez de regressão logística) ou um `cv` interno maior antes de descartar a técnica.

## Próximas etapas sugeridas

1. Revisar os gráficos e escolher hipóteses para o artigo.
2. Investigar por que o stacking não superou os comitês mais simples (meta-modelo alternativo, mais folds internos).
3. Repetir os experimentos com sementes aleatórias diferentes para medir a variabilidade dos resultados.
4. Adicionar análise de erros, robustez, testes estatísticos adicionais e material de apresentação (slides) para a versão final.
