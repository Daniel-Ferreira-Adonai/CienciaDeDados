"""Curva de aprendizado do Random Forest com atributos de veículo/pessoa
(Seção 3.2): treina o mesmo modelo com frações crescentes do treino de 2026
(10%, 25%, 50%, 75%, 100%), mantendo o teste sempre o mesmo, para responder
se mais dados reais (de outros anos, com os mesmos atributos) ajudariam o
modelo - sem precisar baixar nenhum arquivo adicional.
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
import pandas as pd

from sklearn.ensemble import RandomForestClassifier

from src.data_pipeline import (
    MODEL_FEATURE_COLUMNS, VEHICLE_PERSON_FEATURE_COLUMNS, load_vehicle_person_features,
    prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import evaluate_learning_curve


def _save_figure(results: dict, figures_dir: Path) -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    summary["fracao"] = [int(name.rstrip("%")) for name in summary.index]
    summary = summary.sort_values("fracao")

    figure, axis = plt.subplots(figsize=(7.5, 4.5))
    axis.plot(summary["n_train"], summary["f1_macro"].astype(float), marker="o", color="#4a8f65")
    for x, y in zip(summary["n_train"], summary["f1_macro"].astype(float), strict=True):
        axis.annotate(f"{y:.3f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)
    axis.set_title("Curva de aprendizado: Random Forest + atributos de veículo/pessoa")
    axis.set_xlabel("Tamanho do treino (número de acidentes)")
    axis.set_ylabel("F1 macro (conjunto de teste fixo)")
    figure.tight_layout()
    figure.savefig(figures_dir / "curva_aprendizado.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "raw" / "datatran2026.csv")
    parser.add_argument("--input-pessoas", type=Path, default=ROOT / "data" / "raw" / "acidentes2026.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    raw = read_raw_data(args.input)
    modeling = prepare_modeling_data(raw)

    figures_dir = args.output_dir / "figures"
    metrics_dir = args.output_dir / "metrics"
    figures_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Agregando atributos de veículo/pessoa por acidente...")
    vehicle_person = load_vehicle_person_features(args.input_pessoas)
    merged = modeling.copy()
    merged["id"] = raw.loc[modeling.index, "id"]
    merged = merged.merge(vehicle_person, on="id", how="left").drop(columns="id")

    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]
    rf = RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1, **best_params)
    columns = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]

    print("Treinando com frações crescentes do treino (10%, 25%, 50%, 75%, 100%)...")
    results = evaluate_learning_curve(merged, rf, columns, VEHICLE_PERSON_FEATURE_COLUMNS)
    save_json(results, metrics_dir / "curva_aprendizado.json")

    summary = _save_figure(results, figures_dir)
    metric_columns = ["n_train", "accuracy", "balanced_accuracy", "f1_macro"]
    summary[metric_columns].round(4).to_csv(metrics_dir / "curva_aprendizado.csv", encoding="utf-8")

    print()
    print(summary[metric_columns].round(4).to_string())
    print(f"\nResultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
