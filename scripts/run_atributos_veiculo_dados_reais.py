"""Combina os dois experimentos da Seção 3.2, testados juntos pela primeira
vez: atributos de veículo/pessoa (idade, moto, pedestre) + aumento do treino
com acidentes fatais reais de 2024/2025 (agora que os arquivos "Agrupados
por Pessoa" desses dois anos também estão disponíveis em data/raw/).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

from src.data_pipeline import (
    MODEL_FEATURE_COLUMNS, TARGET_CLASS_ORDER, TARGET_COLUMN, VEHICLE_PERSON_FEATURE_COLUMNS,
    load_vehicle_person_features, prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import evaluate_vehicle_features_with_real_augmentation


def _with_vehicle_features(datatran_path: Path, pessoas_path: Path) -> pd.DataFrame:
    """Prepara um ano de acidentes já com os atributos de veículo/pessoa
    somados (merge pelo id do acidente), igual ao feito em
    scripts/run_atributos_veiculo.py para 2026.
    """

    raw = read_raw_data(datatran_path)
    modeling = prepare_modeling_data(raw)
    modeling = modeling.copy()
    modeling["id"] = raw.loc[modeling.index, "id"]
    vehicle = load_vehicle_person_features(pessoas_path)
    merged = modeling.merge(vehicle, on="id", how="left").drop(columns="id")
    return merged


def _save_figure(results: dict, figures_dir: Path, suffix: str = "") -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    order = list(results.keys())
    summary = summary.loc[order]

    figure, axis = plt.subplots(figsize=(8.5, 5))
    colors = ["#4a8f65" if name == "sem_aumento" else "#e8684a" for name in order]
    bars = axis.bar(order, summary["f1_macro"].astype(float), color=colors)
    for bar, value in zip(bars, summary["f1_macro"].astype(float), strict=True):
        axis.annotate(
            f"{value:.4f}", (bar.get_x() + bar.get_width() / 2, value),
            textcoords="offset points", xytext=(0, 6), ha="center", fontsize=10,
        )
    axis.set_title("Random Forest + atributos de veículo/pessoa: aumento com dados reais de 2024/2025")
    axis.set_ylabel("F1 macro (conjunto de teste de 2026)")
    axis.tick_params(axis="x", rotation=12)
    figure.tight_layout()
    figure.savefig(figures_dir / f"atributos_veiculo_dados_reais{suffix}.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    figures_dir = args.output_dir / "figures"
    metrics_dir = args.output_dir / "metrics"
    figures_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Preparando 2026 (treino/teste) com atributos de veículo/pessoa...")
    merged_2026 = _with_vehicle_features(
        args.raw_dir / "datatran2026.csv", args.raw_dir / "acidentes2026.csv",
    )

    print("Preparando acidentes fatais reais de 2024 e 2025, com atributos de veículo/pessoa...")
    extra_2024 = _with_vehicle_features(args.raw_dir / "datatran2024.csv", args.raw_dir / "acidentes2024.csv")
    extra_2025 = _with_vehicle_features(args.raw_dir / "datatran2025.csv", args.raw_dir / "acidentes2025.csv")
    extra_2024 = extra_2024[extra_2024[TARGET_COLUMN] == "Com Vítimas Fatais"].reset_index(drop=True)
    extra_2025 = extra_2025[extra_2025[TARGET_COLUMN] == "Com Vítimas Fatais"].reset_index(drop=True)

    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]

    extras = {
        "+ fatais reais de 2025": extra_2025,
        "+ fatais reais de 2024 e 2025": pd.concat([extra_2024, extra_2025], ignore_index=True),
    }

    print("Treinando com class_weight=\"balanced\" (recalculado a cada aumento)...")
    rf_balanced = RandomForestClassifier(
        n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1, **best_params,
    )
    results_balanced = evaluate_vehicle_features_with_real_augmentation(merged_2026, extras, rf_balanced)
    save_json(results_balanced, metrics_dir / "atributos_veiculo_dados_reais.json")
    summary_balanced = _save_figure(results_balanced, figures_dir)

    # Pesos fixos: calculados uma única vez na proporção ORIGINAL de 2026 (sem
    # aumento), e reaproveitados nos três cenários - ao contrário de
    # class_weight="balanced", que recalcula o peso a cada vez que o treino
    # muda de tamanho, perdendo o "bônus" de raridade da classe fatal assim
    # que ela deixa de ser rara no treino aumentado (Seção 3.2).
    _, _, y_train_original, _ = train_test_split(
        merged_2026, merged_2026[TARGET_COLUMN], test_size=0.2, random_state=42,
        stratify=merged_2026[TARGET_COLUMN],
    )
    fixed_weights = compute_class_weight(
        class_weight="balanced", classes=np.array(TARGET_CLASS_ORDER), y=y_train_original,
    )
    fixed_class_weight = dict(zip(TARGET_CLASS_ORDER, fixed_weights, strict=True))
    print(f"Pesos fixos (calculados só na base original de 2026): {fixed_class_weight}")

    print("Treinando com peso fixo (calculado só na base original de 2026)...")
    rf_fixed = RandomForestClassifier(
        n_estimators=200, class_weight=fixed_class_weight, random_state=42, n_jobs=-1, **best_params,
    )
    results_fixed = evaluate_vehicle_features_with_real_augmentation(merged_2026, extras, rf_fixed)
    save_json(results_fixed, metrics_dir / "atributos_veiculo_dados_reais_peso_fixo.json")
    summary_fixed = _save_figure(results_fixed, figures_dir, suffix="_peso_fixo")

    metric_columns = ["n_train", "accuracy", "balanced_accuracy", "f1_macro"]
    summary_balanced[metric_columns].round(4).to_csv(
        metrics_dir / "atributos_veiculo_dados_reais.csv", encoding="utf-8",
    )
    summary_fixed[metric_columns].round(4).to_csv(
        metrics_dir / "atributos_veiculo_dados_reais_peso_fixo.csv", encoding="utf-8",
    )

    print("\n=== class_weight=\"balanced\" (recalculado) ===")
    print(summary_balanced[metric_columns].round(4).to_string())
    print("\n=== peso fixo (proporção original de 2026) ===")
    print(summary_fixed[metric_columns].round(4).to_string())
    print(f"\nResultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
