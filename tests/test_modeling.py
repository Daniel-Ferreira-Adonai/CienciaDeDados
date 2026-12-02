import unittest

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.data_pipeline import (
    MODEL_FEATURE_COLUMNS, TARGET_CLASS_ORDER, TARGET_COLUMN, VEHICLE_PERSON_FEATURE_COLUMNS,
)
from src.modeling import (
    HOMOGENEOUS_COMMITTEE_PARAM_GRIDS,
    INDIVIDUAL_ALGORITHM_PARAM_GRIDS,
    build_homogeneous_pipeline,
    compute_permutation_importance,
    evaluate_class_balancing_strategies,
    evaluate_heterogeneous_committee,
    evaluate_homogeneous_committees,
    evaluate_individual_algorithms,
    evaluate_learning_curve,
    evaluate_real_data_augmentation,
    evaluate_real_data_augmentation_unbiased,
    evaluate_stacking_committee,
    evaluate_vehicle_features_with_real_augmentation,
    evaluate_vehicle_person_features,
)

CLASSIFICATION_METRIC_KEYS = ("accuracy", "balanced_accuracy", "f1_macro")


def _synthetic_modeling_data(n_rows: int = 250, seed: int = 0) -> pd.DataFrame:
    # Base sintética só para exercitar o pipeline de ponta a ponta rapidamente;
    # não usa a base real (33.694 linhas levaria segundos demais por teste).
    rng = np.random.default_rng(seed)
    data = {
        "dia_semana": rng.choice(["segunda-feira", "sábado", "domingo"], n_rows),
        "hora": rng.integers(0, 24, n_rows),
        "causa_acidente": rng.choice([f"Causa {i}" for i in range(5)], n_rows),
        "tipo_acidente": rng.choice(["Colisão traseira", "Colisão frontal", "Tombamento"], n_rows),
        "fase_dia": rng.choice(["Pleno dia", "Plena Noite"], n_rows),
        "condicao_metereologica": rng.choice(["Céu Claro", "Chuva"], n_rows),
        "tipo_pista": rng.choice(["Simples", "Dupla"], n_rows),
        "uso_solo": rng.choice(["Rural", "Urbano"], n_rows),
        "br": rng.choice(["101", "116", "222"], n_rows),
        "km": rng.uniform(0, 500, n_rows),
        "veiculos": rng.integers(1, 4, n_rows),
        "pessoas": rng.integers(1, 5, n_rows),
        TARGET_COLUMN: rng.choice(TARGET_CLASS_ORDER, n_rows),
    }
    frame = pd.DataFrame(data)
    for column in [c for c in MODEL_FEATURE_COLUMNS if c.startswith("tracado_")]:
        frame[column] = rng.integers(0, 2, n_rows)
    return frame[[*MODEL_FEATURE_COLUMNS, TARGET_COLUMN]]


class IndividualAlgorithmsTests(unittest.TestCase):
    def test_evaluate_individual_algorithms_returns_metrics_for_each_algorithm(self) -> None:
        modeling = _synthetic_modeling_data()
        results = evaluate_individual_algorithms(modeling, cv_folds=2)

        self.assertEqual(set(results.keys()), set(INDIVIDUAL_ALGORITHM_PARAM_GRIDS.keys()))
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")
            self.assertIsInstance(metrics["best_params"], dict)
            self.assertIsInstance(metrics["confusion_matrix"], dict)


class ClassBalancingTests(unittest.TestCase):
    def test_evaluate_class_balancing_strategies_returns_metrics_for_each_strategy(self) -> None:
        modeling = _synthetic_modeling_data()
        results = evaluate_class_balancing_strategies(modeling, cv_folds=2)

        self.assertEqual(set(results.keys()), {"class_weight_balanced", "smote", "smoteenn"})
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")
            self.assertIsInstance(metrics["cv_f1_macro_mean"], float)
            self.assertIsInstance(metrics["cv_f1_macro_std"], float)

    def test_evaluate_real_data_augmentation_only_grows_train(self) -> None:
        modeling = _synthetic_modeling_data()
        extra = _synthetic_modeling_data(n_rows=30, seed=1)
        results = evaluate_real_data_augmentation(modeling, {"aumento": extra})

        self.assertEqual(set(results.keys()), {"sem_aumento", "aumento"})
        self.assertEqual(results["aumento"]["n_test"], results["sem_aumento"]["n_test"])
        self.assertEqual(
            results["aumento"]["n_train"], results["sem_aumento"]["n_train"] + len(extra)
        )
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")

    def test_evaluate_real_data_augmentation_unbiased_only_grows_train(self) -> None:
        modeling = _synthetic_modeling_data()
        extra = _synthetic_modeling_data(n_rows=30, seed=1)
        results = evaluate_real_data_augmentation_unbiased(modeling, {"aumento": extra})

        self.assertEqual(set(results.keys()), {"sem_aumento", "aumento"})
        self.assertEqual(results["aumento"]["n_test"], results["sem_aumento"]["n_test"])
        self.assertEqual(
            results["aumento"]["n_train"], results["sem_aumento"]["n_train"] + len(extra)
        )
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")


class PermutationImportanceTests(unittest.TestCase):
    def test_compute_permutation_importance_returns_one_entry_per_feature(self) -> None:
        modeling = _synthetic_modeling_data()
        features, target = modeling[MODEL_FEATURE_COLUMNS], modeling[TARGET_COLUMN]
        pipeline = build_homogeneous_pipeline("random_forest", {"max_depth": 4})
        pipeline.fit(features, target)

        importances = compute_permutation_importance(pipeline, features, target, n_repeats=2)

        self.assertEqual(set(importances.keys()), set(MODEL_FEATURE_COLUMNS))
        for column, values in importances.items():
            self.assertIsInstance(values["mean"], float, msg=column)
            self.assertIsInstance(values["std"], float, msg=column)


class VehiclePersonFeaturesTests(unittest.TestCase):
    def test_evaluate_vehicle_person_features_returns_both_variants(self) -> None:
        modeling = _synthetic_modeling_data()
        rng = np.random.default_rng(2)
        modeling["idade_media"] = rng.uniform(18, 60, len(modeling))
        modeling["ano_fabricacao_medio"] = rng.uniform(2000, 2026, len(modeling))
        modeling["moto_envolvida"] = rng.integers(0, 2, len(modeling))
        modeling["pedestre_envolvido"] = rng.integers(0, 2, len(modeling))

        results = evaluate_vehicle_person_features(modeling)

        self.assertEqual(set(results.keys()), {"sem_atributos_veiculo", "com_atributos_veiculo"})
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")

    def test_evaluate_vehicle_features_with_real_augmentation_only_grows_train(self) -> None:
        modeling = _synthetic_modeling_data()
        rng = np.random.default_rng(2)
        modeling["idade_media"] = rng.uniform(18, 60, len(modeling))
        modeling["ano_fabricacao_medio"] = rng.uniform(2000, 2026, len(modeling))
        modeling["moto_envolvida"] = rng.integers(0, 2, len(modeling))
        modeling["pedestre_envolvido"] = rng.integers(0, 2, len(modeling))
        extra = _synthetic_modeling_data(n_rows=30, seed=1)
        extra["idade_media"] = rng.uniform(18, 60, len(extra))
        extra["ano_fabricacao_medio"] = rng.uniform(2000, 2026, len(extra))
        extra["moto_envolvida"] = rng.integers(0, 2, len(extra))
        extra["pedestre_envolvido"] = rng.integers(0, 2, len(extra))

        estimator = LogisticRegression(max_iter=200, class_weight="balanced", random_state=0)
        results = evaluate_vehicle_features_with_real_augmentation(
            modeling, {"aumento": extra}, estimator,
        )

        self.assertEqual(set(results.keys()), {"sem_aumento", "aumento"})
        self.assertEqual(results["aumento"]["n_test"], results["sem_aumento"]["n_test"])
        self.assertEqual(
            results["aumento"]["n_train"], results["sem_aumento"]["n_train"] + len(extra)
        )
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")


class LearningCurveTests(unittest.TestCase):
    def test_evaluate_learning_curve_grows_train_size_per_fraction(self) -> None:
        modeling = _synthetic_modeling_data(n_rows=200)
        estimator = LogisticRegression(max_iter=200, class_weight="balanced", random_state=0)

        results = evaluate_learning_curve(
            modeling, estimator, MODEL_FEATURE_COLUMNS, fractions=[0.25, 0.5, 1.0],
        )

        self.assertEqual(set(results.keys()), {"25%", "50%", "100%"})
        sizes = [results[key]["n_train"] for key in ("25%", "50%", "100%")]
        self.assertEqual(sizes, sorted(sizes))
        self.assertLess(sizes[0], sizes[-1])
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")


class CommitteeTests(unittest.TestCase):
    def test_evaluate_homogeneous_committees_returns_metrics_for_each_committee(self) -> None:
        modeling = _synthetic_modeling_data()
        results = evaluate_homogeneous_committees(modeling, cv_folds=2)

        self.assertEqual(set(results.keys()), set(HOMOGENEOUS_COMMITTEE_PARAM_GRIDS.keys()))
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")

    def test_evaluate_heterogeneous_committee_uses_individual_f1_for_weights(self) -> None:
        modeling = _synthetic_modeling_data()
        individual = evaluate_individual_algorithms(modeling, cv_folds=2)
        results = evaluate_heterogeneous_committee(modeling, individual)

        self.assertEqual(set(results.keys()), {"pesos_iguais", "pesos_por_f1_macro"})
        self.assertIsNone(results["pesos_iguais"]["weights"])
        self.assertEqual(
            set(results["pesos_por_f1_macro"]["weights"].keys()), set(individual.keys())
        )
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")

    def test_evaluate_stacking_committee_returns_metrics_for_each_strategy(self) -> None:
        modeling = _synthetic_modeling_data()
        results = evaluate_stacking_committee(modeling)

        self.assertEqual(set(results.keys()), {"sem_passthrough", "com_passthrough"})
        for name, metrics in results.items():
            for key in CLASSIFICATION_METRIC_KEYS:
                self.assertIsInstance(metrics[key], float, msg=f"{name}.{key}")


if __name__ == "__main__":
    unittest.main()
