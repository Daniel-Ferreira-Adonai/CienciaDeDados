"""Testa duas formas de evitar que o Random Forest (com atributos de
veículo/pessoa) passe a apontar fatal demais depois de somar acidentes
fatais reais de 2024/2025 ao treino (Seção 3.2):

1. Amostragem parcial das linhas extras, em vez de somar todas de uma vez.
2. Calibração do limiar de decisão da classe fatal, sem re-treinar nada.

Um terceiro caminho (peso fixo em vez de class_weight="balanced") já foi
testado em scripts/run_atributos_veiculo_dados_reais.py e piorou ainda
mais o resultado - não é repetido aqui.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from sklearn.ensemble import RandomForestClassifier

from src.data_pipeline import (
    TARGET_COLUMN, load_vehicle_person_features, prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import evaluate_fatal_threshold, evaluate_vehicle_features_with_real_augmentation


def _with_vehicle_features(datatran_path: Path, pessoas_path: Path) -> pd.DataFrame:
    raw = read_raw_data(datatran_path)
    modeling = prepare_modeling_data(raw)
    modeling = modeling.copy()
    modeling["id"] = raw.loc[modeling.index, "id"]
    vehicle = load_vehicle_person_features(pessoas_path)
    merged = modeling.merge(vehicle, on="id", how="left").drop(columns="id")
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    metrics_dir = args.output_dir / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Preparando dados (2026 + extras fatais reais de 2024/2025)...")
    merged_2026 = _with_vehicle_features(args.raw_dir / "datatran2026.csv", args.raw_dir / "acidentes2026.csv")
    extra_2024 = _with_vehicle_features(args.raw_dir / "datatran2024.csv", args.raw_dir / "acidentes2024.csv")
    extra_2025 = _with_vehicle_features(args.raw_dir / "datatran2025.csv", args.raw_dir / "acidentes2025.csv")
    extra_2024 = extra_2024[extra_2024[TARGET_COLUMN] == "Com Vítimas Fatais"].reset_index(drop=True)
    extra_2025 = extra_2025[extra_2025[TARGET_COLUMN] == "Com Vítimas Fatais"].reset_index(drop=True)
    extra_all = pd.concat([extra_2024, extra_2025], ignore_index=True)

    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]
    rf = RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1, **best_params)

    # --- Experimento 1: amostragem parcial das linhas extras ---
    print("\n=== Experimento 1: amostragem parcial das linhas extras ===")
    fractions = [0.10, 0.25, 0.50, 1.00]
    subsamples = {
        f"+{int(fraction * 100)}% das extras ({int(len(extra_all) * fraction)} linhas)": (
            extra_all if fraction == 1.0 else extra_all.sample(frac=fraction, random_state=42)
        )
        for fraction in fractions
    }
    results_subsample = evaluate_vehicle_features_with_real_augmentation(merged_2026, subsamples, rf)
    save_json(results_subsample, metrics_dir / "mitigacao_amostragem_parcial.json")
    subsample_table = pd.DataFrame(results_subsample).T[
        ["n_train", "accuracy", "balanced_accuracy", "f1_macro"]
    ].round(4)
    print(subsample_table.to_string())

    # --- Experimento 2: calibração do limiar de decisão ---
    print("\n=== Experimento 2: calibração do limiar de decisão da classe fatal ===")
    thresholds = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]

    print("\nSem aumento (treino original de 2026, só muda o limiar):")
    results_threshold_sem_aumento = evaluate_fatal_threshold(merged_2026, None, rf, thresholds)
    sem_aumento_table = pd.DataFrame(results_threshold_sem_aumento).T[
        ["limiar", "accuracy", "balanced_accuracy", "f1_macro"]
    ].round(4)
    print(sem_aumento_table.to_string())

    print("\nCom aumento total (+2024 e 2025, 37.390 linhas), variando o limiar:")
    results_threshold_aumento = evaluate_fatal_threshold(merged_2026, extra_all, rf, thresholds)
    aumento_table = pd.DataFrame(results_threshold_aumento).T[
        ["limiar", "accuracy", "balanced_accuracy", "f1_macro"]
    ].round(4)
    print(aumento_table.to_string())

    save_json(
        {"sem_aumento": results_threshold_sem_aumento, "com_aumento": results_threshold_aumento},
        metrics_dir / "mitigacao_limiar_decisao.json",
    )
    subsample_table.to_csv(metrics_dir / "mitigacao_amostragem_parcial.csv", encoding="utf-8")
    sem_aumento_table.to_csv(metrics_dir / "mitigacao_limiar_sem_aumento.csv", encoding="utf-8")
    aumento_table.to_csv(metrics_dir / "mitigacao_limiar_com_aumento.csv", encoding="utf-8")

    print(f"\nResultados salvos em: {metrics_dir}")


if __name__ == "__main__":
    main()
