"""Compara aumentar o treino com acidentes reais de outros anos (Seção 3.2).

Em vez de gerar exemplos sintéticos (SMOTE, scripts/run_balanceamento_classes.py),
este script soma ao treino de 2026 acidentes reais "Com Vítimas Fatais" de
2024 e 2025 (mesmo esquema da PRF), a classe mais rara e mais crítica da
base. O conjunto de teste de 2026 nunca é alterado.

Roda duas versões do experimento:

1. Ingênua (evaluate_real_data_augmentation): o ColumnTransformer (incluindo
   o TargetEncoder) é reajustado com os dados extras já misturados ao
   treino - isso introduz um viés de seleção, pois só a classe fatal de
   outro ano entra na conta da média de gravidade por causa_acidente/br.
2. Corrigida (evaluate_real_data_augmentation_unbiased): o TargetEncoder é
   ajustado só nos dados originais de 2026; os exemplos extras só entram já
   transformados por essa régua fixa, sem distorcer a estatística.

As duas são mantidas para documentar o problema encontrado e a correção
aplicada (Seção 3.2 do relatório).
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

from src.data_pipeline import load_additional_class_examples, prepare_modeling_data, read_raw_data, save_json
from src.modeling import evaluate_real_data_augmentation, evaluate_real_data_augmentation_unbiased

VARIATION_LABELS = {
    "sem_aumento": "Sem aumento (baseline)",
    "aumento_2025_fatais": "+ Fatais de 2025",
    "aumento_2024_2025_fatais": "+ Fatais de 2024 e 2025",
}


def _save_figure(results: dict, figures_dir: Path, filename: str, title: str) -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    summary.index = [VARIATION_LABELS.get(name, name) for name in summary.index]
    summary = summary.sort_values("f1_macro", ascending=False)

    figure, axis = plt.subplots(figsize=(7.5, 4.5))
    colors = ["#4a8f65", "#5b8ff9", "#d98c3f"][: len(summary)]
    bars = axis.bar(summary.index, summary["f1_macro"].astype(float), color=colors)
    for bar, value in zip(bars, summary["f1_macro"].astype(float), strict=True):
        axis.text(bar.get_x() + bar.get_width() / 2, value + 0.005, f"{value:.3f}", ha="center", fontsize=9)
    axis.set_title(title)
    axis.set_ylabel("F1 macro")
    axis.tick_params(axis="x", rotation=10)
    figure.tight_layout()
    figure.savefig(figures_dir / filename, dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-2026", type=Path, default=ROOT / "data" / "raw" / "datatran2026.csv",
    )
    parser.add_argument(
        "--input-2025", type=Path, default=ROOT / "data" / "raw" / "datatran2025.csv",
    )
    parser.add_argument(
        "--input-2024", type=Path, default=ROOT / "data" / "raw" / "datatran2024.csv",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "results", help="Diretório dos resultados gerados.",
    )
    args = parser.parse_args()

    raw_2026 = read_raw_data(args.input_2026)
    modeling_2026 = prepare_modeling_data(raw_2026)

    figures_dir = args.output_dir / "figures"
    metrics_dir = args.output_dir / "metrics"
    figures_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Carregando acidentes \"Com Vítimas Fatais\" de 2025 e 2024...")
    fatais_2025 = load_additional_class_examples([args.input_2025], "Com Vítimas Fatais")
    fatais_2024 = load_additional_class_examples([args.input_2024], "Com Vítimas Fatais")
    print(f"  2025: {len(fatais_2025)} acidentes fatais reais disponíveis.")
    print(f"  2024: {len(fatais_2024)} acidentes fatais reais disponíveis.")

    extra_examples = {
        "aumento_2025_fatais": fatais_2025,
        "aumento_2024_2025_fatais": pd.concat([fatais_2024, fatais_2025], ignore_index=True),
    }

    print("\n[Ingênuo] TargetEncoder reajustado com os dados extras (viés de seleção)...")
    results_naive = evaluate_real_data_augmentation(modeling_2026, extra_examples)
    save_json(results_naive, metrics_dir / "balanceamento_dados_reais_ingenuo.json")
    summary_naive = _save_figure(
        results_naive, figures_dir, "balanceamento_dados_reais_ingenuo.png",
        "Aumento com dados reais - versão ingênua (viés de seleção no TargetEncoder)",
    )
    metric_columns = ["n_train", "n_test", "accuracy", "balanced_accuracy", "f1_macro"]
    summary_naive[metric_columns].round(4).to_csv(
        metrics_dir / "balanceamento_dados_reais_ingenuo.csv", encoding="utf-8"
    )
    print(summary_naive[metric_columns].round(4).to_string())

    print("\n[Corrigido] TargetEncoder ajustado só nos dados originais de 2026...")
    results_fixed = evaluate_real_data_augmentation_unbiased(modeling_2026, extra_examples)
    save_json(results_fixed, metrics_dir / "balanceamento_dados_reais.json")
    summary_fixed = _save_figure(
        results_fixed, figures_dir, "balanceamento_dados_reais.png",
        "Aumento do treino com dados reais de outros anos (conjunto de teste de 2026)",
    )
    summary_fixed[metric_columns].round(4).to_csv(
        metrics_dir / "balanceamento_dados_reais.csv", encoding="utf-8"
    )
    print(summary_fixed[metric_columns].round(4).to_string())

    best = summary_fixed["f1_macro"].astype(float).idxmax()
    print(f"\nMelhor variação corrigida (maior F1 macro no teste): {best}")
    print(f"Resultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
