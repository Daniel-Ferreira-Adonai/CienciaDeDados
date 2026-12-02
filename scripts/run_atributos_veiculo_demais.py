"""Estende a demonstração de atributos de veículo/pessoa (Seção 3.2/4.3.2,
scripts/run_atributos_veiculo.py) aos outros oito modelos que ainda não
haviam sido testados com esses atributos: os três algoritmos individuais
restantes (Árvore de Decisão, k-NN, Rede Neural), Gradient Boosting, as duas
estratégias de votação heterogênea e as duas variações de stacking.

Mesma lógica e mesmo split (random_state=42, estratificado) de
evaluate_vehicle_person_features / _evaluate_random_forest: cada modelo é
reajustado com MODEL_FEATURE_COLUMNS + VEHICLE_PERSON_FEATURE_COLUMNS, usando
os hiperparâmetros já vencedores de cada um (Tabelas 3-6 do relatório), sem
repetir nenhuma busca de hiperparâmetros. Resultado documentado como extensão
da mesma demonstração pontual - não substitui os dez modelos principais do
relatório (que continuam sem esses atributos).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sklearn.ensemble import GradientBoostingClassifier, StackingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier

from src.data_pipeline import (
    MODEL_FEATURE_COLUMNS, TARGET_COLUMN, VEHICLE_PERSON_FEATURE_COLUMNS,
    load_vehicle_person_features, prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import _build_preprocessor, _classification_metrics, _heterogeneous_estimators, labels_present

COLUMNS_COM = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]


def _build_models() -> dict[str, object]:
    estimator_names = [name for name, _ in _heterogeneous_estimators()]
    f1_oficial = {"regressao_logistica": 0.4802, "arvore_decisao": 0.501, "knn": 0.3943, "rede_neural_mlp": 0.4588}
    pesos_por_f1 = [f1_oficial[name] for name in estimator_names]

    return {
        "arvore_decisao": DecisionTreeClassifier(
            max_depth=6, min_samples_leaf=5, class_weight="balanced", random_state=42,
        ),
        "knn": KNeighborsClassifier(n_neighbors=11, weights="distance"),
        "rede_neural_mlp": MLPClassifier(
            hidden_layer_sizes=(32,), alpha=1e-3, max_iter=200, early_stopping=True, random_state=42,
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=150, max_depth=3, learning_rate=0.1, min_samples_leaf=20, random_state=42,
        ),
        "votacao_pesos_iguais": VotingClassifier(
            estimators=_heterogeneous_estimators(), voting="soft", weights=None,
        ),
        "votacao_pesos_por_f1_macro": VotingClassifier(
            estimators=_heterogeneous_estimators(), voting="soft", weights=pesos_por_f1,
        ),
        "stacking_sem_passthrough": StackingClassifier(
            estimators=_heterogeneous_estimators(),
            final_estimator=LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            stack_method="predict_proba", passthrough=False, cv=3,
        ),
        "stacking_com_passthrough": StackingClassifier(
            estimators=_heterogeneous_estimators(),
            final_estimator=LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            stack_method="predict_proba", passthrough=True, cv=3,
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "raw" / "datatran2026.csv")
    parser.add_argument("--input-pessoas", type=Path, default=ROOT / "data" / "raw" / "acidentes2026.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    raw = read_raw_data(args.input)
    modeling = prepare_modeling_data(raw)

    metrics_dir = args.output_dir / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)

    print("Agregando atributos de veículo/pessoa por acidente...")
    vehicle_person = load_vehicle_person_features(args.input_pessoas)

    merged = modeling.copy()
    merged["id"] = raw.loc[modeling.index, "id"]
    merged = merged.merge(vehicle_person, on="id", how="left").drop(columns="id")

    target = merged[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        merged, target, test_size=0.2, random_state=42, stratify=target,
    )

    results: dict[str, dict] = {}
    for name, estimator in _build_models().items():
        print(f"Treinando {name} com atributos de veículo/pessoa...")
        pipeline = Pipeline(
            steps=[
                ("preprocess", _build_preprocessor(VEHICLE_PERSON_FEATURE_COLUMNS)),
                ("classifier", estimator),
            ]
        )
        pipeline.fit(x_train[COLUMNS_COM], y_train)
        predictions = pipeline.predict(x_test[COLUMNS_COM])
        results[name] = {
            "n_train": int(len(x_train)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
        print(f"  F1 macro: {results[name]['f1_macro']:.4f}")

    save_json(results, metrics_dir / "atributos_veiculo_demais.json")
    print(f"\nResultados salvos em: {metrics_dir / 'atributos_veiculo_demais.json'}")


if __name__ == "__main__":
    main()
