# Checklist de entrega - Sprint 4

Este arquivo segue o mesmo padrão dos checklists anteriores (`checklist_sprint_1.md`, `checklist_sprint_3.md`). O enunciado oficial da Sprint 4 (`docs/artigo/Sprint_4.pdf`) já foi conferido: prazo 11/11/2026 a 25/11/2026, 13 itens de entrega, sem exigir um tipo específico de tarefa (classificação ou regressão) - a tarefa deste projeto continua sendo classificação multiclasse (`classificacao_acidente`), como nas sprints anteriores.

**Correção aplicada em 22/11/2026:** existia um `docs/artigo/relatorio_sprint_3e4_formato_modelo.pdf` com conteúdo de regressão (índice de gravidade contínuo) que não correspondia ao código nem aos resultados reais do repositório; esse arquivo foi removido. Os scripts `scripts/build_sprint1_report.py` e `scripts/build_sprint1_report_modelo.py` agora geram o documento final único e cumulativo (seções desde a Sprint 1 até a Sprint 4) diretamente em `docs/artigo/relatorio_final.pdf` e `docs/artigo/relatorio_final_formato_modelo.pdf`, e já foram reexecutados - o conteúdo desses dois arquivos bate com `results/metrics/` (classificação, Random Forest como melhor modelo). Os PDFs `relatorio_sprint_1.pdf` e `relatorio_sprint_1_formato_modelo.pdf` voltaram a conter só o registro histórico da própria Sprint 1 e não são mais regenerados por esses scripts.

## Pronto no repositório

- [x] Seção 1 - Introdução (problema, objetivo, perguntas de pesquisa).
- [x] Seções 2.1 a 2.6 - Fundamentação teórica (aprendizado de máquina, classificação, algoritmos individuais, comitês, comitês homogêneos e heterogêneos).
- [x] Seção 3.5 - Comitês Homogêneos (Random Forest e Gradient Boosting, com grade de hiperparâmetros e valor escolhido).
- [x] Seção 3.6 - Comitês Heterogêneos (VotingClassifier com votação soft entre os 4 algoritmos individuais, 2 estratégias de peso) e Seção 3.6.1 - Comitê de Stacking (StackingClassifier, com e sem passthrough).
- [x] Seção 3.8 - Configuração Experimental (ambiente, bibliotecas, sementes).
- [x] Seção 4.3 - Parte 3 - Comitês Homogêneos (resultados + comparação com algoritmos individuais).
- [x] Seção 4.4 - Parte 4 - Comitês Heterogêneos (resultados + comparação com individuais e homogêneos) e Seção 4.4.1 - Comitê de Stacking.
- [x] Seção 4.5 - Comparação Geral dos Resultados (tabela e gráfico com os 10 modelos).
- [x] Seção 5 - Conclusão (síntese, resposta às perguntas de pesquisa, trabalhos futuros).
- [x] Código em `src/modeling.py` (`evaluate_homogeneous_committees`, `evaluate_heterogeneous_committee`, `evaluate_stacking_committee`) e `scripts/run_committees.py`, com testes em `tests/test_modeling.py`.
- [x] Relatórios PDF regenerados e revisados: `docs/artigo/relatorio_final.pdf` e `relatorio_final_formato_modelo.pdf`.
- [x] Comparação de estratégias de balanceamento de classes (`class_weight="balanced"` vs SMOTE vs SMOTEENN), a pedido explícito da professora dado o desbalanceamento das três classes - `src/modeling.py` (`evaluate_class_balancing_strategies`), `scripts/run_balanceamento_classes.py`, resultados em `results/metrics/balanceamento_classes.json`, incorporado à Seção 3.2 dos relatórios.
- [x] Comparação de aumento do treino com dados reais (acidentes "Com Vítimas Fatais" de 2024/2025, em vez de sintéticos) - `src/data_pipeline.py` (`load_additional_class_examples`), `src/modeling.py` (`evaluate_real_data_augmentation`, `evaluate_real_data_augmentation_unbiased`), `scripts/run_balanceamento_dados_reais.py`, resultados em `results/metrics/balanceamento_dados_reais.json` (versão corrigida) e `balanceamento_dados_reais_ingenuo.json` (versão com o viés, mantida para documentar o problema), incorporado à Seção 3.2 dos relatórios. Encontramos e corrigimos um viés de seleção no TargetEncoder (misturar só a classe fatal de outro ano distorcia a média de gravidade por causa_acidente/br); depois da correção, o efeito é neutro (sem ganho nem perda real de F1 macro) - mantivemos o treino original de 2026.
- [x] Importância por permutação dos atributos no melhor modelo (Random Forest) - `src/modeling.py` (`compute_permutation_importance`), `scripts/run_importancia_variaveis.py`, resultados em `results/metrics/importancia_permutacao.json` e `results/figures/importancia_permutacao.png`, incorporado como nova Seção 4.3.1 dos relatórios (Figura 11). Confirma diretamente no modelo treinado o achado da EDA: tipo_acidente domina isolado (queda de 0,135 no F1 macro), mais de 4x o segundo colocado (causa_acidente, 0,033).
- [x] Demonstração de atributos de veículo/pessoa (idade média, ano médio de fabricação do veículo, presença de moto/pedestre), agregados do arquivo PRF "Agrupados por Pessoa" - inspirado em Scholz e Pinheiro (2023, Seção 2.7) - `src/data_pipeline.py` (`load_vehicle_person_features`), `src/modeling.py` (`evaluate_vehicle_person_features`), `scripts/run_atributos_veiculo.py`, resultados em `results/metrics/atributos_veiculo.json` e `importancia_permutacao_com_veiculo.json`, incorporado como nova Seção 4.3.2 dos relatórios (Tabela 11, Figuras 12-13). Ganho real: F1 macro do Random Forest sobe de 0,5574 para 0,6178 (+10,8%); `moto_envolvida` se torna o atributo mais importante do modelo, superando `tipo_acidente`. Documentado como demonstração pontual - não substitui os atributos dos dez modelos principais (exigiria versionar um segundo arquivo da PRF por ano).
- [x] Combinação final: atributos de veículo/pessoa + aumento do treino com acidentes fatais reais de 2024/2025 (agora com os arquivos "Agrupados por Pessoa" desses dois anos também disponíveis) - `src/modeling.py` (`evaluate_vehicle_features_with_real_augmentation`, `evaluate_fatal_threshold`), `scripts/run_atributos_veiculo_dados_reais.py`, `scripts/run_mitigacao_fatal_demais.py`, resultados em `results/metrics/atributos_veiculo_dados_reais*.json`, `mitigacao_amostragem_parcial.json`, `mitigacao_limiar_decisao.json`, incorporado como nova Seção 4.3.3 dos relatórios (Tabela 12, Figura 14). Somar todas as linhas extras piorou o F1 macro (0,6178 → 0,5861) ao tornar a classe fatal comum demais no treino (7,3% → 33,2%); peso fixo pela proporção original piorou ainda mais (0,4440). O que funcionou: amostragem parcial (10% das linhas extras: 0,6263) e, principalmente, calibrar o limiar de decisão da classe fatal (0,60) combinado com o aumento total - **0,6332 de F1 macro, o melhor resultado de todo o projeto**, identificando 75 acidentes fatais a mais que o modelo oficial (181 → 256 de 493 casos reais no teste).

## Ações da equipe antes de enviar

- [x] Documento da Sprint 3 revisado conforme a professora (item 1 do enunciado): não há um PDF separado da Sprint 3 - a correção pedida pela professora (usar F1 macro em vez de acurácia simples como métrica de seleção/comparação, dado o desbalanceamento das classes) já está incorporada em `docs/artigo/relatorio_final_formato_modelo.pdf` e `relatorio_final.pdf`, que cobrem as seções da Sprint 3 (3.3, 3.4, 3.7, 4.2) junto com as da Sprint 4.
- [ ] Atualizar o quadro Kanban no Trello com as atividades da Sprint 4 e compartilhar com a professora.
- [ ] Executar os comandos abaixo em uma máquina do grupo e abrir os dois PDFs gerados para uma última conferência.
- [ ] Fazer commit e dar push de tudo (código, testes, resultados e relatórios) no GitHub - nada deste trabalho foi commitado ainda.

## Como reproduzir o material

Na raiz do repositório, com o CSV salvo em `data/raw/datatran2026.csv`:

```powershell
.\.venv\Scripts\Activate.ps1
python scripts/run_eda.py
python scripts/run_individual_algorithms.py
python scripts/run_committees.py
python scripts/run_balanceamento_classes.py
python scripts/run_balanceamento_dados_reais.py
python scripts/run_importancia_variaveis.py
python scripts/run_atributos_veiculo.py
python scripts/run_atributos_veiculo_dados_reais.py
python scripts/run_mitigacao_fatal_demais.py
python scripts/build_sprint1_report.py
python scripts/build_sprint1_report_modelo.py
python -m pytest tests/ -q
```

## Sugestão de cartões para o Trello

Cadastre somente os responsáveis e as datas que realmente ocorreram:

- Escrever a fundamentação teórica (Seções 2.1-2.6)
- Implementar e comparar os comitês homogêneos (Random Forest, Gradient Boosting)
- Implementar e comparar os comitês heterogêneos (VotingClassifier e StackingClassifier)
- Comparar geral: individuais x homogêneos x heterogêneos x stacking
- Escrever a Introdução e a Conclusão
- Atualizar os relatórios (Seções 1, 2.1-2.6, 3.5, 3.6, 3.8, 4.3, 4.4, 4.5, 5)
- Revisar o documento da Sprint 3 conforme feedback da professora
- Revisar entrega e publicar no GitHub
- Atualizar o Trello e compartilhar com a professora
