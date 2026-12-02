# Checklist de entrega - Sprint 3

Prazo: 26/10/2026 a 11/11/2026 (ver `Sprint_3.pdf`). Este arquivo separa o que já está pronto no repositório do que ainda exige uma ação real da equipe.

## Pronto no repositório

- [x] Seção 3.3 - Divisão dos Dados (divisão 80/20, random_state=42, validação cruzada de 3 folds para hiperparâmetros).
- [x] Seção 3.4 - Algoritmos Individuais (Regressão Linear, Árvore de Decisão, k-NN, Rede Neural, com grade de hiperparâmetros e valor escolhido).
- [x] Seção 3.7 - Métricas de Avaliação (MAE, RMSE, R², justificadas para o alvo contínuo).
- [x] Seção 4.2 - Parte 2 - Algoritmos Individuais (tabela de resultados + discussão de qual algoritmo foi melhor e por quê).
- [x] Código do Sprint 3 em `src/modeling.py` (`evaluate_individual_algorithms`) e `scripts/run_individual_algorithms.py`, com teste em `tests/test_modeling.py`.
- [x] Relatórios PDF regenerados e revisados: `docs/artigo/relatorio_sprint_1.pdf` e `relatorio_sprint_1_formato_modelo.pdf` (este último segue a estrutura do modelo da disciplina, como o enunciado exige).

## Ações da equipe antes de enviar

- [ ] Reler as sugestões da professora sobre o documento da Sprint 2 e revisar o relatório de acordo; reenviar pelo AVA.
- [ ] Atualizar o quadro Kanban no Trello com as atividades da Sprint 3 e compartilhar com a professora.
- [ ] Conferir se os nomes, matrículas e e-mails da equipe no `README.md` estão corretos.
- [ ] Executar os comandos abaixo em uma máquina do grupo e abrir os dois PDFs gerados para uma última conferência.
- [ ] Fazer commit e dar push de tudo (código, testes, resultados e relatórios) no GitHub - nada deste trabalho foi commitado ainda.

## Como reproduzir o material

Na raiz do repositório, com o CSV salvo em `data/raw/datatran2026.csv`:

```powershell
.\.venv\Scripts\Activate.ps1
python scripts/run_eda.py
python scripts/run_individual_algorithms.py
python scripts/build_sprint1_report.py
python scripts/build_sprint1_report_modelo.py
python -m pytest tests/ -q
```

## Sugestão de cartões para o Trello

Cadastre somente os responsáveis e as datas que realmente ocorreram:

- Implementar divisão de dados e validação cruzada para hiperparâmetros
- Implementar e comparar os quatro algoritmos individuais
- Escolher e justificar as métricas de avaliação (MAE, RMSE, R²)
- Analisar os resultados e discutir qual algoritmo foi melhor e por quê
- Atualizar os relatórios (Seções 3.3, 3.4, 3.7, 4.2)
- Revisar o documento da Sprint 2 conforme feedback da professora
- Revisar entrega e publicar no GitHub
- Atualizar o Trello e compartilhar com a professora
