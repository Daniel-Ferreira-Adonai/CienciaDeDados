"""Compara estratégias de balanceamento de classes (Seção 3.2 do relatório).

A professora pediu explicitamente para testar uma técnica de balanceamento,
dado o forte desbalanceamento das três classes (Com Vítimas Feridas 77,26%,
Sem Vítimas 15,42%, Com Vítimas Fatais 7,32%). Compara, na mesma Regressão
Logística e divisão treino/teste da baseline: class_weight="balanced" (usado
no restante do projeto), SMOTE e SMOTEENN.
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
from src.modeling import evaluate_class_balancing_strategies

STRATEGY_LABELS = {
    "class_weight_balanced": 'class_weight="balanced"',
    "smote": "SMOTE",
    "smoteenn": "SMOTEENN",
}


def _save_figure(results: dict, figures_dir: Path) -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    summary.index = [STRATEGY_LABELS.get(name, name) for name in summary.index]
    summary = summary.sort_values("f1_macro", ascending=False)

    figure, axis = plt.subplots(figsize=(7, 4.5))
    colors = ["#4a8f65", "#5b8ff9", "#d98c3f"][: len(summary)]
    bars = axis.bar(summary.index, summary["f1_macro"].astype(float), color=colors)
    for bar, value in zip(bars, summary["f1_macro"].astype(float), strict=True):
        axis.text(bar.get_x() + bar.get_width() / 2, value + 0.005, f"{value:.3f}", ha="center", fontsize=9)
    axis.set_title("Estratégias de balanceamento de classes (conjunto de teste)")
    axis.set_ylabel("F1 macro")
    figure.tight_layout()
    figure.savefig(figures_dir / "balanceamento_classes.png", dpi=180, bbox_inches="tight")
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

    print("Comparando estratégias de balanceamento (class_weight, SMOTE, SMOTEENN)...")
    results = evaluate_class_balancing_strategies(modeling)
    save_json(results, metrics_dir / "balanceamento_classes.json")

    summary = _save_figure(results, figures_dir)
    metric_columns = ["cv_f1_macro_mean", "cv_f1_macro_std", "accuracy", "balanced_accuracy", "f1_macro"]
    summary[metric_columns].astype(float).round(4).to_csv(
        metrics_dir / "balanceamento_classes.csv", encoding="utf-8"
    )

    print(summary[metric_columns].astype(float).round(4).to_string())
    best = summary["f1_macro"].astype(float).idxmax()
    print(f"\nMelhor estratégia de balanceamento (maior F1 macro no teste): {best}")
    print(f"Resultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
