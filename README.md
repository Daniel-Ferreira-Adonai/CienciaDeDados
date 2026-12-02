# Classificação da gravidade de acidentes em rodovias federais

Projeto acadêmico da disciplina de Ciência de Dados (UNIFOR), desenvolvido pela equipe para analisar acidentes registrados pela Polícia Rodoviária Federal (PRF). O problema é classificar cada acidente em uma das **três categorias publicadas pela própria PRF** (`classificacao_acidente`): sem vítimas, com vítimas feridas ou com vítimas fatais, expondo também a probabilidade de cada classe (`predict_proba`) - ver `src/data_pipeline.py`.

## Escopo desta entrega

Esta versão estabelece a base reproduzível do projeto:

- leitura do CSV bruto com validação do esquema;
- perfil da base e gráficos exploratórios da distribuição das classes;
- tratamento do único rótulo ausente por contingência a partir de `mortos`, `feridos`, `feridos_leves` e `feridos_graves` (colunas de desfecho nunca entram como atributo do modelo);
- preparação de uma base de modelagem com imputação, codificação categórica e transformação do horário;
- baseline de regressão logística para criar uma referência quantitativa (acurácia, acurácia balanceada, F1 macro, matriz de confusão), incluindo `predict_proba`;
- documentação para que todos os integrantes executem o mesmo fluxo.

A Sprint 3 adicionou a comparação de quatro algoritmos individuais (Regressão Logística, Árvore de Decisão, k-NN e Rede Neural) com busca de hiperparâmetros - ver `scripts/run_individual_algorithms.py`. A Sprint 4 adicionou dois comitês homogêneos (Random Forest, Gradient Boosting), um comitê heterogêneo por votação soft (`VotingClassifier`) e um comitê de stacking (`StackingClassifier`) entre os quatro algoritmos individuais - ver `scripts/run_committees.py`; Random Forest é o melhor modelo entre todos os dez avaliados até aqui (maior F1 macro). O roteiro completo da disciplina ainda prevê avaliação estatística, análise de erros, robustez, artigo e slides, a serem adicionados em etapas posteriores.

## Dados e controle de vazamento

O recorte atual é `datatran2026.csv`, com acidentes de 01/01/2026 a 31/07/2026. O arquivo original tem 30 colunas e não é versionado por ser um artefato bruto grande. Cada integrante deve baixá-lo do [Drive da equipe](https://drive.google.com/file/d/1A3IirNm0AzRaSosA1IS94DOVmvKsn0Ol/view) e salvá-lo como `data/raw/datatran2026.csv`. As instruções estão em [`data/raw/README.md`](data/raw/README.md).

**Atenção:** o PDF do trabalho menciona SSPDS-CE/IBGE como fonte, enquanto esta implementação usa o recorte PRF já escolhido pela equipe. Confirmem essa compatibilidade com a professora antes da entrega final.

As colunas de desfecho (`mortos`, `feridos`, `feridos_leves`, `feridos_graves`, `ilesos` e `ignorados`) não entram como atributos dos modelos. Elas só podem apoiar a derivação ou a validação do rótulo, pois usá-las como entrada seria vazamento de dados.

## Instalação

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Execução reproduzível

Na raiz do repositório, com o CSV em `data/raw/`:

```bash
python scripts/run_eda.py
```

O comando gera:

- `results/metrics/data_profile.json`: perfil e auditoria da base;
- `results/metrics/baseline_metrics.json`: métricas da baseline (acurácia, acurácia balanceada, F1 macro, matriz de confusão);
- `results/metrics/baseline_predicoes.csv`: previsões e `predict_proba` da baseline no conjunto de teste;
- `results/figures/`: distribuição das classes, ausências, variáveis numéricas e gravidade por tipo de acidente/fase do dia;
- `data/processed/modeling_base.csv`: base derivada local, também ignorada pelo Git.

Para comparar algoritmos individuais (Árvore de Decisão, k-NN, Rede Neural) com a baseline:

```bash
python scripts/run_individual_algorithms.py
```

O comando gera `results/metrics/individual_algorithms.json`, `individual_algorithms_comparacao.csv` e `results/figures/comparacao_algoritmos_individuais.png`.

Para comparar comitês homogêneos (Random Forest, Gradient Boosting), o comitê heterogêneo por votação (`VotingClassifier`) e o comitê de stacking (`StackingClassifier`) com tudo o que veio antes:

```bash
python scripts/run_committees.py
```

O comando gera `results/metrics/homogeneous_committees.json`, `heterogeneous_committee.json`, `stacking_committee.json`, `comparacao_geral_modelos.csv` e `results/figures/comparacao_geral_modelos.png`.

Para comparar estratégias de balanceamento de classes (`class_weight="balanced"`, SMOTE, SMOTEENN), a pedido explícito da professora dado o desbalanceamento das três classes:

```bash
python scripts/run_balanceamento_classes.py
```

O comando gera `results/metrics/balanceamento_classes.json`, `balanceamento_classes.csv` e `results/figures/balanceamento_classes.png`.

Para comparar o aumento do treino com acidentes reais "Com Vítimas Fatais" de outros anos (2024 e 2025, em vez de exemplos sintéticos) - requer `data/raw/datatran2024.csv` e `data/raw/datatran2025.csv`, baixados do mesmo portal da PRF:

```bash
python scripts/run_balanceamento_dados_reais.py
```

O comando gera `results/metrics/balanceamento_dados_reais.json`, `balanceamento_dados_reais.csv` e `results/figures/balanceamento_dados_reais.png`.

Para calcular a importância por permutação dos atributos no melhor modelo (Random Forest) - requer `results/metrics/homogeneous_committees.json`, gerado por `run_committees.py`:

```bash
python scripts/run_importancia_variaveis.py
```

O comando gera `results/metrics/importancia_permutacao.json` e `results/figures/importancia_permutacao.png`.

Para demonstrar o ganho de atributos de veículo/pessoa (idade média dos envolvidos, ano médio de fabricação do veículo, presença de moto e de pedestre), inspirado em Scholz e Pinheiro (2023) - requer `data/raw/acidentes2026.csv` (arquivo "Agrupados por Pessoa" da PRF) e `results/metrics/homogeneous_committees.json`:

```bash
python scripts/run_atributos_veiculo.py
```

O comando gera `results/metrics/atributos_veiculo.json`, `atributos_veiculo.csv`, `importancia_permutacao_com_veiculo.json`, e as figuras `atributos_veiculo.png` e `importancia_permutacao_com_veiculo.png`. É uma demonstração pontual (Seção 3.2/4.3.2 do relatório) - não substitui os atributos usados pelos dez modelos principais.

## Relatório técnico

O relatório é um único documento vivo, revisado a cada sprint (atualmente na Sprint 4). Depois de executar `run_eda.py`, `run_individual_algorithms.py`, `run_committees.py`, `run_balanceamento_classes.py`, `run_balanceamento_dados_reais.py`, `run_importancia_variaveis.py` e `run_atributos_veiculo.py`, gere o PDF com:

```bash
python scripts/build_sprint1_report.py          # versão em prosa livre -> docs/artigo/relatorio_final.pdf
python scripts/build_sprint1_report_modelo.py    # segue a estrutura do modelo da disciplina -> docs/artigo/relatorio_final_formato_modelo.pdf
```

Os dois scripts leem os mesmos resultados em `results/` e geram o documento final único, cumulativo, com todas as seções pedidas desde a Sprint 1 (introdução, base de dados e EDA), passando pela Sprint 2 (trabalhos relacionados, pré-processamento) e Sprint 3 (divisão dos dados, algoritmos individuais, métricas) até a Sprint 4 (comitês homogêneos e heterogêneos, comparação geral, conclusão). Os PDFs com nome `relatorio_sprint_1*.pdf` em `docs/artigo/` são o registro histórico da própria Sprint 1 (não atualizado) e não são mais regenerados por esses scripts. O roteiro de conferência de cada sprint, incluindo os itens do Trello, está em [`docs/checklist_sprint_1.md`](docs/checklist_sprint_1.md), [`docs/checklist_sprint_3.md`](docs/checklist_sprint_3.md) e [`docs/checklist_sprint_4.md`](docs/checklist_sprint_4.md).

Para usar outro arquivo:

```bash
python scripts/run_eda.py --input caminho/para/base.csv
```

## Estrutura

```text
data/raw/          CSV bruto local e instruções de obtenção
data/processed/   bases derivadas, não versionadas
notebooks/         análises exploratórias e experimentos interativos
src/               pipeline de dados e modelos reutilizáveis
scripts/           pontos de entrada executáveis
models/            modelos treinados (não versionados)
results/           métricas e figuras produzidas
docs/              documentação técnica e do artigo
```

## Equipe

| Nome | Matrícula | E-mail |
|---|---:|---|
| Daniel Felix | 2320432 | d.calpi100@gmail.com |
| Maximus Ulisses | 2320436 | Ulissesmagalhaes308@gmail.com |
| Josue Castro | 2320426 | josubeba115@gmail.com |
| Davi Klein | 2327146 | davimonteklein1711@gmail.com |

Disciplina: Ciência de Dados — Universidade de Fortaleza (UNIFOR).
