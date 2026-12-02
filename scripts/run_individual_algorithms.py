"""Compara algoritmos individuais (Sprint 3 / Seção 3.4-4.2 do relatório).

Reusa a mesma base de modelagem e divisão treino/teste da baseline (Seção
3.2), para que os resultados sejam diretamente comparáveis. Random Forest e
Gradient Boosting não entram aqui por serem comitês homogêneos (Seção 3.5).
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

from src.data_pipeline import prepare_modeling_data, read_raw_data, save_json
from src.modeling import evaluate_individual_algorithms

ALGORITHM_LABELS = {
    "regressao_logistica": "Regressão Logística",
    "arvore_decisao": "Árvore de Decisão",
    "knn": "k-NN",
    "rede_neural_mlp": "Rede Neural (MLP)",
}


def _save_comparison_figure(results: dict, figures_dir: Path) -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    summary.index = [ALGORITHM_LABELS.get(name, name) for name in summary.index]
    summary = summary.sort_values("f1_macro", ascending=False)

    figure, (axis_accuracy, axis_f1) = plt.subplots(1, 2, figsize=(12, 5))
    colors = ["#5b8ff9", "#4a8f65", "#d98c3f", "#e8684a"][: len(summary)]

    bars = axis_accuracy.bar(summary.index, summary["accuracy"].astype(float), color=colors)
    for bar, value in zip(bars, summary["accuracy"].astype(float), strict=True):
        axis_accuracy.text(bar.get_x() + bar.get_width() / 2, value + 0.01, f"{value:.3f}", ha="center", fontsize=9)
    axis_accuracy.set_title("Acurácia - maior é melhor")
    axis_accuracy.set_ylabel("Acurácia")
    axis_accuracy.tick_params(axis="x", rotation=15)

    bars = axis_f1.bar(summary.index, summary["f1_macro"].astype(float), color=colors)
    for bar, value in zip(bars, summary["f1_macro"].astype(float), strict=True):
        axis_f1.text(bar.get_x() + bar.get_width() / 2, value + 0.003, f"{value:.3f}", ha="center", fontsize=9)
    axis_f1.set_title("F1 macro - maior é melhor")
    axis_f1.set_ylabel("F1 macro")
    axis_f1.tick_params(axis="x", rotation=15)

    figure.suptitle("Comparação dos algoritmos individuais (conjunto de teste)")
    figure.tight_layout()
    figure.savefig(figures_dir / "comparacao_algoritmos_individuais.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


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

    results = evaluate_individual_algorithms(modeling)
    save_json(results, metrics_dir / "individual_algorithms.json")
    summary = _save_comparison_figure(results, figures_dir)
    metric_columns = ["accuracy", "balanced_accuracy", "precision_macro", "recall_macro", "f1_macro"]
    summary[metric_columns].astype(float).round(4).to_csv(
        metrics_dir / "individual_algorithms_comparacao.csv", encoding="utf-8"
    )

    print(summary[metric_columns].astype(float).round(4).to_string())
    best = summary["f1_macro"].astype(float).idxmax()
    print(f"\nMelhor algoritmo individual (maior F1 macro): {best}")
    print(f"Resultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
