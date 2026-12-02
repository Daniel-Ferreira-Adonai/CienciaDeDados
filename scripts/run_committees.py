"""Compara comitês homogêneos e heterogêneos (Sprint 4 / Seções 3.5-4.5 do relatório).

Reusa a mesma base de modelagem e divisão treino/teste dos demais scripts,
para que os resultados sejam diretamente comparáveis à baseline e aos
algoritmos individuais (scripts/run_individual_algorithms.py).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from sklearn.model_selection import train_test_split

from src.data_pipeline import MODEL_FEATURE_COLUMNS, TARGET_COLUMN, prepare_modeling_data, read_raw_data, save_json
from src.modeling import (
    build_homogeneous_pipeline,
    build_individual_pipeline,
    build_stacking_pipeline,
    build_voting_pipeline,
    evaluate_heterogeneous_committee,
    evaluate_homogeneous_committees,
    evaluate_individual_algorithms,
    evaluate_stacking_committee,
    labels_present,
    predict_proba_table,
)

LABELS = {
    "regressao_logistica": "Regressão Logística",
    "arvore_decisao": "Árvore de Decisão",
    "knn": "k-NN",
    "rede_neural_mlp": "Rede Neural (MLP)",
    "random_forest": "Random Forest",
    "gradient_boosting": "Gradient Boosting",
    "pesos_iguais": "Comitê Heterogêneo (pesos iguais)",
    "pesos_por_f1_macro": "Comitê Heterogêneo (pesos por F1 macro)",
    "sem_passthrough": "Comitê Stacking (sem passthrough)",
    "com_passthrough": "Comitê Stacking (com passthrough)",
}


def _overall_summary(
    individual: dict, homogeneous: dict, heterogeneous: dict, stacking: dict
) -> pd.DataFrame:
    rows = []
    for group, results in (
        ("Individual", individual),
        ("Comitê homogêneo", homogeneous),
        ("Comitê heterogêneo", heterogeneous),
        ("Comitê stacking", stacking),
    ):
        for name, metrics in results.items():
            rows.append(
                {
                    "grupo": group,
                    "modelo": LABELS.get(name, name),
                    "chave": name,
                    "accuracy": metrics["accuracy"],
                    "balanced_accuracy": metrics["balanced_accuracy"],
                    "f1_macro": metrics["f1_macro"],
                }
            )
    return pd.DataFrame(rows).sort_values("f1_macro", ascending=False).reset_index(drop=True)


def _save_overall_figure(summary: pd.DataFrame, figures_dir: Path) -> None:
    group_colors = {
        "Individual": "#5b8ff9",
        "Comitê homogêneo": "#4a8f65",
        "Comitê heterogêneo": "#d98c3f",
        "Comitê stacking": "#9c6ade",
    }
    colors = [group_colors[group] for group in summary["grupo"]]

    figure, (axis_accuracy, axis_f1) = plt.subplots(1, 2, figsize=(13, 6))
    bars = axis_accuracy.barh(summary["modelo"], summary["accuracy"], color=colors)
    for bar, value in zip(bars, summary["accuracy"], strict=True):
        axis_accuracy.text(value + 0.005, bar.get_y() + bar.get_height() / 2, f"{value:.3f}", va="center", fontsize=8.5)
    axis_accuracy.invert_yaxis()
    axis_accuracy.set_title("Acurácia - maior é melhor")
    axis_accuracy.set_xlabel("Acurácia")

    bars = axis_f1.barh(summary["modelo"], summary["f1_macro"], color=colors)
    for bar, value in zip(bars, summary["f1_macro"], strict=True):
        axis_f1.text(value + 0.005, bar.get_y() + bar.get_height() / 2, f"{value:.3f}", va="center", fontsize=8.5)
    axis_f1.invert_yaxis()
    axis_f1.set_title("F1 macro - maior é melhor")
    axis_f1.set_xlabel("F1 macro")
    axis_f1.set_yticklabels([])

    handles = [plt.Rectangle((0, 0), 1, 1, color=color) for color in group_colors.values()]
    figure.legend(handles, group_colors.keys(), loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.03))
    figure.suptitle("Comparação geral: individuais x comitês homogêneos x heterogêneos x stacking")
    figure.tight_layout(rect=(0, 0.05, 1, 1))
    figure.savefig(figures_dir / "comparacao_geral_modelos.png", dpi=180, bbox_inches="tight")
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, default=ROOT / "data" / "raw" / "datatran2026.csv",
        help="Caminho para o CSV bruto.",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "results", help="Diretório dos resultados gerados.",
    )
    args = parser.parse_args()

    raw = read_raw_data(args.input)
    modeling = prepare_modeling_data(raw)

    figures_dir = args.output_dir / "figures"
    metrics_dir = args.output_dir / "metrics"
    figures_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Avaliando algoritmos individuais (necessário para os pesos do comitê heterogêneo)...")
    individual = evaluate_individual_algorithms(modeling)

    print("Avaliando comitês homogêneos (Random Forest, Gradient Boosting)...")
    homogeneous = evaluate_homogeneous_committees(modeling)
    save_json(homogeneous, metrics_dir / "homogeneous_committees.json")

    print("Avaliando comitê heterogêneo (VotingClassifier)...")
    heterogeneous = evaluate_heterogeneous_committee(modeling, individual)
    save_json(heterogeneous, metrics_dir / "heterogeneous_committee.json")

    print("Avaliando comitê de stacking (StackingClassifier)...")
    stacking = evaluate_stacking_committee(modeling)
    save_json(stacking, metrics_dir / "stacking_committee.json")

    summary = _overall_summary(individual, homogeneous, heterogeneous, stacking)
    summary.drop(columns="chave").round(4).to_csv(
        metrics_dir / "comparacao_geral_modelos.csv", index=False, encoding="utf-8"
    )
    _save_overall_figure(summary, figures_dir)

    # Reajusta o modelo vencedor (maior F1 macro) e exporta sua tabela de
    # probabilidade por classe (predict_proba) - segunda demonstração
    # concreta do pedido da professora, agora para o melhor modelo entre
    # todos os 10 comparados nesta sprint, não só a baseline.
    best = summary.iloc[0]
    features, target = modeling[MODEL_FEATURE_COLUMNS], modeling[TARGET_COLUMN]
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=42, stratify=target,
    )
    if best["grupo"] == "Individual":
        best_pipeline = build_individual_pipeline(best["chave"], individual[best["chave"]]["best_params"])
    elif best["grupo"] == "Comitê homogêneo":
        best_pipeline = build_homogeneous_pipeline(best["chave"], homogeneous[best["chave"]]["best_params"])
    elif best["grupo"] == "Comitê heterogêneo":
        best_pipeline = build_voting_pipeline(heterogeneous[best["chave"]]["weights"])
    else:
        best_pipeline = build_stacking_pipeline(passthrough=best["chave"] == "com_passthrough")
    best_pipeline.fit(x_train, y_train)
    labels = labels_present(target)
    melhor_modelo_predicoes = predict_proba_table(best_pipeline, x_test, y_test, labels)
    melhor_modelo_predicoes.to_csv(
        metrics_dir / "melhor_modelo_predicoes.csv", index=False, encoding="utf-8"
    )
    print(f"\nMelhor modelo geral ({best['modelo']}): probabilidades exportadas em melhor_modelo_predicoes.csv")

    print()
    print(summary.drop(columns="chave").round(4).to_string(index=False))
    print(f"\nResultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
