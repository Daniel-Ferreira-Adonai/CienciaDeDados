"""Compara a Regressão Logística e o Random Forest com e sem atributos de
veículo e pessoa (Seção 3.2), agregados do arquivo PRF "Agrupados por
Pessoa", e mede a importância por permutação desses atributos no modelo
treinado (Seção 4.3.2).

Scholz e Pinheiro (2023, Seção 2.7) encontraram que atributos de veículo
foram os que mais melhoraram a capacidade preditiva, entre três cenários
testados (base, ambiente, veículo). Este script testa uma versão enxuta
dessa ideia nesta base (idade média dos envolvidos, ano médio de fabricação
do veículo, presença de moto e de pedestre), sem precisar da tabela FIPE
nem de marca/modelo do veículo. Resultado documentado como demonstração
pontual (Seção 3.2/4.3.2), sem substituir os dez modelos principais do
relatório (que continuam sem esses atributos).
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
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from src.data_pipeline import (
    MODEL_FEATURE_COLUMNS, TARGET_COLUMN, VEHICLE_PERSON_FEATURE_COLUMNS,
    load_vehicle_person_features, prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import _build_preprocessor, compute_permutation_importance, evaluate_vehicle_person_features

VARIATION_LABELS = {
    "sem_atributos_veiculo": "Regressão Logística - sem atributos",
    "com_atributos_veiculo": "Regressão Logística - com atributos",
    "random_forest_sem_atributos": "Random Forest - sem atributos",
    "random_forest_com_atributos": "Random Forest - com atributos",
}


def _save_comparison_figure(results: dict, figures_dir: Path) -> pd.DataFrame:
    summary = pd.DataFrame(results).T
    summary.index = [VARIATION_LABELS.get(name, name) for name in summary.index]
    summary = summary.sort_values("f1_macro", ascending=False)

    figure, axis = plt.subplots(figsize=(8, 4.5))
    colors = ["#4a8f65", "#4a8f65", "#5b8ff9", "#5b8ff9"][: len(summary)]
    bars = axis.bar(summary.index, summary["f1_macro"].astype(float), color=colors)
    for bar, value in zip(bars, summary["f1_macro"].astype(float), strict=True):
        axis.text(bar.get_x() + bar.get_width() / 2, value + 0.005, f"{value:.3f}", ha="center", fontsize=9)
    axis.set_title("Atributos de veículo/pessoa: antes e depois (conjunto de teste)")
    axis.set_ylabel("F1 macro")
    axis.tick_params(axis="x", rotation=12)
    figure.tight_layout()
    figure.savefig(figures_dir / "atributos_veiculo.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


def _evaluate_random_forest(merged: pd.DataFrame, best_params: dict, random_state: int = 42) -> dict:
    target = merged[TARGET_COLUMN]
    columns_sem = MODEL_FEATURE_COLUMNS
    columns_com = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]

    x_train, x_test, y_train, y_test = train_test_split(
        merged, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    from src.modeling import _classification_metrics, labels_present

    labels = labels_present(target)
    results = {}
    fitted_pipeline_com = None
    for name, columns, extra in (
        ("random_forest_sem_atributos", columns_sem, None),
        ("random_forest_com_atributos", columns_com, VEHICLE_PERSON_FEATURE_COLUMNS),
    ):
        rf = RandomForestClassifier(
            n_estimators=200, class_weight="balanced", random_state=random_state, n_jobs=-1, **best_params,
        )
        pipeline = Pipeline(steps=[("preprocess", _build_preprocessor(extra)), ("classifier", rf)])
        pipeline.fit(x_train[columns], y_train)
        predictions = pipeline.predict(x_test[columns])
        results[name] = {
            "n_train": int(len(x_train)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
        if name == "random_forest_com_atributos":
            fitted_pipeline_com = (pipeline, x_test[columns], y_test)
    return results, fitted_pipeline_com


def _save_importance_figure(importances: dict, figures_dir: Path, filename: str, title: str, top_n: int = 12):
    summary = pd.DataFrame(importances).T.sort_values("mean", ascending=False).head(top_n)
    figure, axis = plt.subplots(figsize=(8, 5.5))
    colors = ["#d98c3f" if name in VEHICLE_PERSON_FEATURE_COLUMNS else "#4a8f65" for name in summary.index]
    axis.barh(summary.index[::-1], summary["mean"][::-1], xerr=summary["std"][::-1], color=colors[::-1])
    axis.set_title(title)
    axis.set_xlabel("Queda no F1 macro ao embaralhar o atributo (importância)")
    figure.tight_layout()
    figure.savefig(figures_dir / filename, dpi=180, bbox_inches="tight")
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
    print(f"  {len(vehicle_person)} acidentes com atributos de veículo/pessoa disponíveis.")

    # O índice de `modeling` é preservado de `raw` por prepare_modeling_data
    # (nunca reseta o índice), então o id de cada linha pode ser recuperado
    # diretamente de `raw` por esse índice, sem risco de desalinhamento.
    merged = modeling.copy()
    merged["id"] = raw.loc[modeling.index, "id"]
    merged = merged.merge(vehicle_person, on="id", how="left").drop(columns="id")
    n_sem_correspondencia = merged["moto_envolvida"].isna().sum()
    print(f"  {n_sem_correspondencia} acidentes sem correspondência no arquivo de pessoas (ficam com atributos ausentes).")

    print("Comparando a Regressão Logística com e sem os atributos de veículo/pessoa...")
    results_lr = evaluate_vehicle_person_features(merged)

    print("Comparando o Random Forest (melhor modelo) com e sem os atributos de veículo/pessoa...")
    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]
    results_rf, fitted_com = _evaluate_random_forest(merged, best_params)

    results = {**results_lr, **results_rf}
    save_json(results, metrics_dir / "atributos_veiculo.json")

    summary = _save_comparison_figure(results, figures_dir)
    metric_columns = ["accuracy", "balanced_accuracy", "f1_macro"]
    summary[metric_columns].round(4).to_csv(metrics_dir / "atributos_veiculo.csv", encoding="utf-8")
    print()
    print(summary[metric_columns].round(4).to_string())

    print("\nCalculando importância por permutação do Random Forest com atributos de veículo/pessoa...")
    pipeline_com, x_test_com, y_test_com = fitted_com
    importances = compute_permutation_importance(pipeline_com, x_test_com, y_test_com)
    save_json(importances, metrics_dir / "importancia_permutacao_com_veiculo.json")
    importance_summary = _save_importance_figure(
        importances, figures_dir, "importancia_permutacao_com_veiculo.png",
        "Importância por permutação com atributos de veículo/pessoa (Random Forest)",
    )
    print(importance_summary.round(4).to_string())

    print(f"\nResultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
