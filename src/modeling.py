"""Modelos de classificação e metricas para estabelecer uma linha de base"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from category_encoders import TargetEncoder
from imblearn.combine import SMOTEENN
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier, RandomForestClassifier, StackingClassifier, VotingClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_score, recall_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from .data_pipeline import (
    CATEGORICAL_HIGH_CARDINALITY_COLUMNS, CATEGORICAL_LOW_CARDINALITY_COLUMNS,
    MODEL_FEATURE_COLUMNS, NUMERIC_COLUMNS, TARGET_CLASS_ORDER, TARGET_COLUMN,
    TRACADO_FLAG_COLUMNS, VEHICLE_PERSON_FEATURE_COLUMNS,
)

NUMERIC_AND_FLAG_COLUMNS = [*NUMERIC_COLUMNS, *TRACADO_FLAG_COLUMNS]


def _one_hot_encoder() -> OneHotEncoder:
    """Mantém compatibilidade entre versões recentes e anteriores do sklearn."""

    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def _build_preprocessor(extra_numeric_columns: list[str] | None = None) -> ColumnTransformer:
    """Pré-processamento compartilhado por todos os estimadores do projeto.

    Fica dentro do Pipeline de cada modelo para ser ajustado apenas no
    conjunto de treino, evitando vazamento de informação para o teste.

    `extra_numeric_columns` soma colunas numéricas além de
    NUMERIC_AND_FLAG_COLUMNS, sem afetar nenhum dos dez modelos já
    comparados neste relatório (que sempre chamam esta função sem
    argumento) - usado só pelo experimento de atributos de veículo/pessoa
    (Seção 3.2, evaluate_vehicle_person_features).
    """

    categorical_low_card = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("one_hot", _one_hot_encoder()),
        ]
    )
    # causa_acidente (69 categorias) e br (110 categorias) são codificadas pela
    # média do alvo em vez de one-hot: one-hot nessas duas colunas geraria ~180
    # colunas majoritariamente esparsas e categorias nunca vistas no treino
    # apareceriam no teste. TargetEncoder resume cada categoria em um único
    # número; como o alvo é categórico (3 classes em ordem de gravidade), a
    # biblioteca ordinal-codifica as classes internamente antes de calcular a
    # média - uma aproximação razoável aqui, já que as classes já têm uma
    # ordem natural de gravidade. Como o sklearn ajusta o ColumnTransformer
    # apenas no treino, não há vazamento do teste.
    categorical_high_card = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("target_encode", TargetEncoder()),
        ]
    )
    numeric = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("categorical_low_card", categorical_low_card, CATEGORICAL_LOW_CARDINALITY_COLUMNS),
            ("categorical_high_card", categorical_high_card, CATEGORICAL_HIGH_CARDINALITY_COLUMNS),
            ("numeric", numeric, [*NUMERIC_AND_FLAG_COLUMNS, *(extra_numeric_columns or [])]),
        ],
        remainder="drop",
    )


def build_baseline_pipeline() -> Pipeline:
    return Pipeline(
        steps=[
            ("preprocess", _build_preprocessor()),
            (
                "classifier",
                # O balanceamento dá mais peso às classes minoritárias (Sem
                # Vítimas e Com Vítimas Fatais são muito menos frequentes que
                # Com Vítimas Feridas), tornando o F1 macro uma referência
                # mais informativa que a acurácia simples.
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            ),
        ]
    )


def _classification_metrics(
    y_test: pd.Series, predictions: Any, labels: list[str],
) -> dict[str, Any]:
    matrix = confusion_matrix(y_test, predictions, labels=labels)
    report = classification_report(
        y_test, predictions, labels=labels, output_dict=True, zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, predictions)),
        "precision_macro": float(precision_score(y_test, predictions, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_test, predictions, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_test, predictions, average="macro", zero_division=0)),
        "confusion_matrix": {
            true_label: {
                pred_label: int(matrix[i, j]) for j, pred_label in enumerate(labels)
            }
            for i, true_label in enumerate(labels)
        },
        "classification_report": report,
    }


def labels_present(target: pd.Series) -> list[str]:
    """Classes presentes em `target`, na ordem de gravidade (TARGET_CLASS_ORDER)."""

    present = set(target.unique())
    return [label for label in TARGET_CLASS_ORDER if label in present]


def predict_proba_table(
    pipeline: Pipeline, x_test: pd.DataFrame, y_test: pd.Series, labels: list[str],
) -> pd.DataFrame:
    """Monta uma tabela com a classe real, a prevista e a probabilidade de
    cada uma das 3 classes (predict_proba) - a professora pediu explicitamente
    para mostrar essa probabilidade em vez de só a classe prevista.
    """

    probabilities = pipeline.predict_proba(x_test)
    # predict_proba ordena as colunas pelas classes vistas no treino
    # (pipeline.classes_), não necessariamente por TARGET_CLASS_ORDER.
    proba_columns = {
        f"proba_{label}": probabilities[:, list(pipeline.classes_).index(label)]
        for label in labels
    }
    return pd.DataFrame(
        {
            "classe_real": y_test.to_numpy(),
            "classe_prevista": pipeline.predict(x_test),
            **proba_columns,
        }
    ).reset_index(drop=True)


def compute_permutation_importance(
    pipeline: Pipeline, x_test: pd.DataFrame, y_test: pd.Series,
    scoring: str = "f1_macro", n_repeats: int = 10, random_state: int = 42,
) -> dict[str, dict[str, float]]:
    """Importância por permutação de um modelo já treinado (Seção 4.3): mede
    quanto o F1 macro piora, no conjunto de teste, ao embaralhar os valores
    de um atributo original por vez (mantendo os demais intactos), repetindo
    `n_repeats` vezes para estimar um desvio padrão. Diferente da correlação
    univariada da EDA (Seção 4.1), mede o efeito direto no modelo treinado,
    já considerando interações entre atributos - e funciona com qualquer
    `Pipeline` (incluindo o pré-processamento), pois embaralha as colunas
    originais de `x_test`, não as colunas já codificadas internamente.
    """

    result = permutation_importance(
        pipeline, x_test, y_test, scoring=scoring, n_repeats=n_repeats,
        random_state=random_state, n_jobs=-1,
    )
    return {
        column: {"mean": float(mean), "std": float(std)}
        for column, mean, std in zip(
            x_test.columns, result.importances_mean, result.importances_std, strict=True,
        )
    }


def evaluate_baseline(
    data: pd.DataFrame, random_state: int = 42
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Treina uma regressão logística e retorna métricas e previsões com probabilidade por classe."""

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    # A estratificação mantém aproximadamente a mesma proporção de classes em
    # treino e teste, essencial para comparar modelos de forma justa.
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )
    model = build_baseline_pipeline()
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = {
        "model": "Regressão Logística + OneHotEncoder (baixa cardinalidade) + TargetEncoder (alta cardinalidade)",
        "random_state": random_state, "test_size": 0.2,
        "n_train": int(len(x_train)), "n_test": int(len(x_test)),
        **_classification_metrics(y_test, predictions, labels),
    }
    comparison = predict_proba_table(model, x_test, y_test, labels)
    return metrics, comparison


def evaluate_class_balancing_strategies(
    data: pd.DataFrame, random_state: int = 42, cv_folds: int = 3,
) -> dict[str, Any]:
    """Compara estratégias de balanceamento de classes na Regressão Logística
    (Seção 3.2), a pedido explícito da professora dado o forte desbalanceamento
    das três classes (Com Vítimas Feridas 77,26%, Sem Vítimas 15,42%, Com
    Vítimas Fatais 7,32%, Seção 3.1).

    Três estratégias são comparadas, todas com o mesmo pré-processamento
    (Seção 3.2) e a mesma divisão treino/teste (Seção 3.3): peso balanceado
    por classe (class_weight="balanced", usado no restante do projeto),
    sobreamostragem sintética da classe minoritária (SMOTE) e SMOTE combinado
    à limpeza de vizinhos ambíguos (SMOTEENN). O ranqueamento entre
    estratégias usa validação cruzada de 3 folds só no treino (a mesma lógica
    de escolha de hiperparâmetros da Seção 3.4); o desempenho no teste
    também é reportado, só como referência final.

    SMOTE e SMOTEENN só podem reamostrar o treino de cada fold, nunca o
    teste - por isso usam um Pipeline do imbalanced-learn (que aplica a
    reamostragem apenas durante o fit, nunca no predict), em vez do Pipeline
    padrão do scikit-learn.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )
    cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=random_state)

    strategies: dict[str, Pipeline] = {
        "class_weight_balanced": Pipeline(
            steps=[
                ("preprocess", _build_preprocessor()),
                (
                    "classifier",
                    LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state),
                ),
            ]
        ),
        "smote": ImbPipeline(
            steps=[
                ("preprocess", _build_preprocessor()),
                ("resample", SMOTE(random_state=random_state)),
                ("classifier", LogisticRegression(max_iter=1000, random_state=random_state)),
            ]
        ),
        "smoteenn": ImbPipeline(
            steps=[
                ("preprocess", _build_preprocessor()),
                ("resample", SMOTEENN(random_state=random_state)),
                ("classifier", LogisticRegression(max_iter=1000, random_state=random_state)),
            ]
        ),
    }

    results: dict[str, Any] = {}
    for name, pipeline in strategies.items():
        scores = cross_val_score(
            pipeline, x_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1,
        )
        fitted = clone(pipeline)
        fitted.fit(x_train, y_train)
        predictions = fitted.predict(x_test)
        results[name] = {
            "cv_f1_macro_mean": float(scores.mean()),
            "cv_f1_macro_std": float(scores.std()),
            "n_train": int(len(x_train)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_real_data_augmentation(
    data: pd.DataFrame, extra_examples: dict[str, pd.DataFrame], random_state: int = 42,
) -> dict[str, Any]:
    """Compara aumentar o treino com exemplos reais de outros anos (em vez de
    sintéticos, como o SMOTE da Seção 3.2) contra a baseline sem aumento, na
    mesma Regressão Logística.

    `extra_examples` mapeia o nome de cada variação testada para um
    DataFrame de linhas extras (já no formato de `prepare_modeling_data`,
    Seção 3.2) a somar ao treino. Essas linhas nunca entram no conjunto de
    teste de 2026 (sempre o mesmo, Seção 3.3), que é separado antes de
    qualquer aumento - a comparação mede só o efeito de mais dados de
    treino, sem mudar o que está sendo avaliado.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    results: dict[str, Any] = {}
    variations: dict[str, pd.DataFrame | None] = {"sem_aumento": None, **extra_examples}
    for name, extra in variations.items():
        if extra is None:
            x_train_variant, y_train_variant = x_train, y_train
        else:
            x_train_variant = pd.concat(
                [x_train, extra[MODEL_FEATURE_COLUMNS]], ignore_index=True,
            )
            y_train_variant = pd.concat(
                [y_train, extra[TARGET_COLUMN]], ignore_index=True,
            )
        pipeline = build_baseline_pipeline()
        pipeline.fit(x_train_variant, y_train_variant)
        predictions = pipeline.predict(x_test)
        results[name] = {
            "n_train": int(len(x_train_variant)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_real_data_augmentation_unbiased(
    data: pd.DataFrame, extra_examples: dict[str, pd.DataFrame], random_state: int = 42,
) -> dict[str, Any]:
    """Mesma comparação de evaluate_real_data_augmentation, mas corrigindo o
    viés de seleção do TargetEncoder identificado na análise (Seção 3.2): o
    pré-processador é ajustado (fit) só nos dados originais de treino de
    2026, nunca nos exemplos extras de outros anos - esses só são somados já
    transformados por essa mesma régua fixa. Isso evita que a média de
    gravidade por causa_acidente/br fique distorcida por uma amostra parcial
    (só uma classe) de outro ano, mantendo o restante do protocolo idêntico
    a evaluate_real_data_augmentation.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    preprocessor = _build_preprocessor()
    x_train_encoded = preprocessor.fit_transform(x_train, y_train)
    x_test_encoded = preprocessor.transform(x_test)

    results: dict[str, Any] = {}
    variations: dict[str, pd.DataFrame | None] = {"sem_aumento": None, **extra_examples}
    for name, extra in variations.items():
        if extra is None:
            x_train_variant, y_train_variant = x_train_encoded, y_train
        else:
            extra_encoded = preprocessor.transform(extra[MODEL_FEATURE_COLUMNS])
            x_train_variant = np.vstack([x_train_encoded, extra_encoded])
            y_train_variant = pd.concat([y_train, extra[TARGET_COLUMN]], ignore_index=True)
        classifier = LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=random_state,
        )
        classifier.fit(x_train_variant, y_train_variant)
        predictions = classifier.predict(x_test_encoded)
        results[name] = {
            "n_train": int(len(x_train_variant)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_vehicle_features_with_real_augmentation(
    data: pd.DataFrame, extra_examples: dict[str, pd.DataFrame], estimator: Any, random_state: int = 42,
) -> dict[str, Any]:
    """Combina os dois experimentos anteriores da Seção 3.2, testados juntos
    pela primeira vez: atributos de veículo/pessoa (Seção 4.3.2) + aumento do
    treino com acidentes fatais reais de outros anos. `data` e cada
    DataFrame em `extra_examples` já devem conter MODEL_FEATURE_COLUMNS,
    VEHICLE_PERSON_FEATURE_COLUMNS e TARGET_COLUMN - os atributos de veículo
    dos anos extras vêm do arquivo "Agrupados por Pessoa" do próprio ano.
    Mesma correção do viés de seleção do TargetEncoder de
    evaluate_real_data_augmentation_unbiased: o pré-processador é ajustado
    só no treino original, nunca nos exemplos extras.
    """

    columns = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]
    target = data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        data, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    preprocessor = _build_preprocessor(VEHICLE_PERSON_FEATURE_COLUMNS)
    x_train_encoded = preprocessor.fit_transform(x_train[columns], y_train)
    x_test_encoded = preprocessor.transform(x_test[columns])

    results: dict[str, Any] = {}
    variations: dict[str, pd.DataFrame | None] = {"sem_aumento": None, **extra_examples}
    for name, extra in variations.items():
        if extra is None:
            x_train_variant, y_train_variant = x_train_encoded, y_train
        else:
            extra_encoded = preprocessor.transform(extra[columns])
            x_train_variant = np.vstack([x_train_encoded, extra_encoded])
            y_train_variant = pd.concat([y_train, extra[TARGET_COLUMN]], ignore_index=True)
        model = clone(estimator)
        model.fit(x_train_variant, y_train_variant)
        predictions = model.predict(x_test_encoded)
        results[name] = {
            "n_train": int(len(x_train_variant)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_fatal_threshold(
    data: pd.DataFrame,
    extra: pd.DataFrame | None,
    estimator: Any,
    thresholds: list[float],
    fatal_label: str = "Com Vítimas Fatais",
    random_state: int = 42,
) -> dict[str, Any]:
    """Testa se calibrar o limiar de decisão da classe fatal recupera
    precisão sem precisar mexer no treino: em vez do argmax padrão do
    predict(), só classifica como `fatal_label` quando P(fatal) >= limiar;
    caso contrário, usa o argmax entre as outras duas classes. `extra`
    (pode ser None) segue o mesmo contrato de
    evaluate_vehicle_features_with_real_augmentation - colunas de
    veículo/pessoa já somadas, se houver.
    """

    columns = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]
    target = data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        data, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    preprocessor = _build_preprocessor(VEHICLE_PERSON_FEATURE_COLUMNS)
    x_train_encoded = preprocessor.fit_transform(x_train[columns], y_train)
    x_test_encoded = preprocessor.transform(x_test[columns])
    if extra is not None:
        extra_encoded = preprocessor.transform(extra[columns])
        x_train_encoded = np.vstack([x_train_encoded, extra_encoded])
        y_train = pd.concat([y_train, extra[TARGET_COLUMN]], ignore_index=True)

    model = clone(estimator)
    model.fit(x_train_encoded, y_train)
    probabilities = model.predict_proba(x_test_encoded)
    class_order = list(model.classes_)
    fatal_column = class_order.index(fatal_label)
    other_columns = [i for i in range(len(class_order)) if i != fatal_column]

    results: dict[str, Any] = {}
    for threshold in thresholds:
        is_fatal = probabilities[:, fatal_column] >= threshold
        other_best = np.array(other_columns)[probabilities[:, other_columns].argmax(axis=1)]
        predicted_index = np.where(is_fatal, fatal_column, other_best)
        predictions = [class_order[index] for index in predicted_index]
        results[f"limiar_{threshold:.2f}"] = {
            "limiar": threshold, **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_out_of_time_generalization(
    train_data: pd.DataFrame,
    future_datasets: dict[str, pd.DataFrame],
    estimator: Any,
    thresholds: list[float],
    fatal_label: str = "Com Vítimas Fatais",
    random_state: int = 42,
) -> dict[str, Any]:
    """Testa se o modelo generaliza para anos inteiros nunca vistos (Seção
    4.3.3, teste de generalização real).

    Separa `train_data` (2026) em treino (60%), validação (20%) e teste de
    mesma época (20%). O limiar de decisão da classe fatal é escolhido
    SÓ pela validação - nunca pelo teste nem pelos anos futuros -,
    corrigindo o viés de "espiar a prova" do limiar calibrado diretamente
    no teste (Seção 4.3.3). O mesmo modelo e o mesmo limiar, sem nenhum
    reajuste, são então aplicados a cada DataFrame de `future_datasets`
    (ex.: os anos inteiros de 2024 e 2025, todas as classes) - a prova mais
    próxima de "usar isso de verdade" que dá pra simular sem esperar um
    ano futuro acontecer.
    """

    columns = [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS]
    target = train_data[TARGET_COLUMN]
    labels = labels_present(target)

    x_train, x_rest, y_train, y_rest = train_test_split(
        train_data, target, test_size=0.4, random_state=random_state, stratify=target,
    )
    x_val, x_test, y_val, y_test = train_test_split(
        x_rest, y_rest, test_size=0.5, random_state=random_state, stratify=y_rest,
    )

    preprocessor = _build_preprocessor(VEHICLE_PERSON_FEATURE_COLUMNS)
    x_train_encoded = preprocessor.fit_transform(x_train[columns], y_train)
    model = clone(estimator)
    model.fit(x_train_encoded, y_train)

    class_order = list(model.classes_)
    fatal_column = class_order.index(fatal_label)
    other_columns = [i for i in range(len(class_order)) if i != fatal_column]

    def _predict_with_threshold(probabilities: np.ndarray, threshold: float) -> list[str]:
        is_fatal = probabilities[:, fatal_column] >= threshold
        other_best = np.array(other_columns)[probabilities[:, other_columns].argmax(axis=1)]
        predicted_index = np.where(is_fatal, fatal_column, other_best)
        return [class_order[index] for index in predicted_index]

    x_val_encoded = preprocessor.transform(x_val[columns])
    val_probabilities = model.predict_proba(x_val_encoded)
    best_threshold, best_f1 = 0.5, -1.0
    validation_curve: dict[str, Any] = {}
    for threshold in thresholds:
        predictions = _predict_with_threshold(val_probabilities, threshold)
        metrics = _classification_metrics(y_val, predictions, labels)
        validation_curve[f"limiar_{threshold:.2f}"] = metrics
        if metrics["f1_macro"] > best_f1:
            best_f1, best_threshold = metrics["f1_macro"], threshold

    datasets: dict[str, tuple[pd.DataFrame, pd.Series]] = {
        "teste_2026_mesma_epoca": (x_test[columns], y_test),
    }
    for name, frame in future_datasets.items():
        datasets[name] = (frame[columns], frame[TARGET_COLUMN])

    evaluation: dict[str, Any] = {}
    for name, (x_eval, y_eval) in datasets.items():
        x_eval_encoded = preprocessor.transform(x_eval)
        probabilities = model.predict_proba(x_eval_encoded)
        default_predictions = [class_order[index] for index in probabilities.argmax(axis=1)]
        threshold_predictions = _predict_with_threshold(probabilities, best_threshold)
        evaluation[name] = {
            "n": int(len(x_eval)),
            "argmax_padrao": _classification_metrics(y_eval, default_predictions, labels),
            f"limiar_{best_threshold:.2f}": _classification_metrics(y_eval, threshold_predictions, labels),
        }

    return {
        "limiar_escolhido_na_validacao": best_threshold,
        "validacao": validation_curve,
        "avaliacao": evaluation,
    }


def evaluate_vehicle_person_features(data: pd.DataFrame, random_state: int = 42) -> dict[str, Any]:
    """Compara a Regressão Logística com e sem atributos de veículo e pessoa
    (idade média, ano médio de fabricação do veículo, presença de moto e de
    pedestre, Seção 3.2) agregados do arquivo PRF "Agrupados por Pessoa" -
    testados a pedido explícito, inspirado no achado de Scholz e Pinheiro
    (2023, Seção 2.7) de que atributos de veículo foram os que mais
    melhoraram a capacidade preditiva, entre os cenários testados por eles.

    `data` já deve conter MODEL_FEATURE_COLUMNS, VEHICLE_PERSON_FEATURE_COLUMNS
    e TARGET_COLUMN (ver scripts/run_atributos_veiculo.py para o merge pelo
    id do acidente); linhas sem correspondência no arquivo de pessoas (~1%
    dos acidentes) ficam com os atributos extras ausentes, imputados pela
    mediana como os demais numéricos do pipeline (Seção 3.2).
    """

    target = data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        data, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    variants: dict[str, tuple[list[str], list[str] | None]] = {
        "sem_atributos_veiculo": (MODEL_FEATURE_COLUMNS, None),
        "com_atributos_veiculo": (
            [*MODEL_FEATURE_COLUMNS, *VEHICLE_PERSON_FEATURE_COLUMNS],
            VEHICLE_PERSON_FEATURE_COLUMNS,
        ),
    }
    results: dict[str, Any] = {}
    for name, (columns, extra_numeric) in variants.items():
        pipeline = Pipeline(
            steps=[
                ("preprocess", _build_preprocessor(extra_numeric)),
                (
                    "classifier",
                    LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state),
                ),
            ]
        )
        pipeline.fit(x_train[columns], y_train)
        predictions = pipeline.predict(x_test[columns])
        results[name] = {
            "n_train": int(len(x_train)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


def evaluate_learning_curve(
    data: pd.DataFrame, estimator: Any, columns: list[str], extra_numeric: list[str] | None = None,
    fractions: list[float] | None = None, random_state: int = 42,
) -> dict[str, Any]:
    """Curva de aprendizado: treina o mesmo modelo com frações crescentes do
    treino (mantendo o teste sempre o mesmo) para diagnosticar se o teto de
    desempenho atual é falta de dados (curva ainda subindo em 100% do treino)
    ou falta de sinal nas colunas disponíveis (curva já achatada) - Seção
    3.2. Complementa evaluate_real_data_augmentation_unbiased sem precisar de
    arquivos adicionais de outros anos: usa só os dados já existentes de
    2026, variando quanto deles o modelo vê durante o treino.
    """

    target = data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        data, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    results: dict[str, Any] = {}
    for fraction in fractions or [0.1, 0.25, 0.5, 0.75, 1.0]:
        if fraction >= 1.0:
            x_subset, y_subset = x_train, y_train
        else:
            x_subset, _, y_subset, _ = train_test_split(
                x_train, y_train, train_size=fraction, random_state=random_state, stratify=y_train,
            )
        pipeline = Pipeline(
            steps=[
                ("preprocess", _build_preprocessor(extra_numeric)),
                ("classifier", clone(estimator)),
            ]
        )
        pipeline.fit(x_subset[columns], y_subset)
        predictions = pipeline.predict(x_test[columns])
        results[f"{int(round(fraction * 100))}%"] = {
            "n_train": int(len(x_subset)), "n_test": int(len(x_test)),
            **_classification_metrics(y_test, predictions, labels),
        }
    return results


# Algoritmos individuais (um único estimador, sem comitê) avaliados na Seção
# 3.4/4.2 do relatório. Random Forest e Gradient Boosting não entram aqui por
# serem comitês homogêneos de árvores (Seção 3.5, ver build_baseline_pipeline).
# Cada entrada é (estimador-base, grade de hiperparâmetros para GridSearchCV).
# knn usa apenas números ímpares de vizinhos para nunca empatar a votação
# entre classes.
INDIVIDUAL_ALGORITHM_PARAM_GRIDS: dict[str, tuple[Any, dict[str, list[Any]]]] = {
    "regressao_logistica": (
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42), {},
    ),
    "arvore_decisao": (
        DecisionTreeClassifier(class_weight="balanced", random_state=42),
        {
            "classifier__max_depth": [6, 10, 14, None],
            "classifier__min_samples_leaf": [5, 20],
        },
    ),
    "knn": (
        KNeighborsClassifier(),
        {
            "classifier__n_neighbors": [11, 21, 41],
            "classifier__weights": ["uniform", "distance"],
        },
    ),
    "rede_neural_mlp": (
        MLPClassifier(random_state=42, max_iter=200, early_stopping=True),
        {
            "classifier__hidden_layer_sizes": [(32,), (64, 32)],
            "classifier__alpha": [1e-4, 1e-3],
        },
    ),
}


def evaluate_individual_algorithms(
    data: pd.DataFrame, random_state: int = 42, cv_folds: int = 3
) -> dict[str, dict[str, Any]]:
    """Compara algoritmos individuais com busca de hiperparâmetros (GridSearchCV).

    Usa a mesma divisão treino/teste de evaluate_baseline (mesmo random_state e
    test_size) para que os resultados sejam diretamente comparáveis à
    baseline. Cada hiperparâmetro é escolhido pelo F1 macro médio em validação
    cruzada no treino; o conjunto de teste só é usado na avaliação final.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    results: dict[str, dict[str, Any]] = {}
    for name, (estimator, param_grid) in INDIVIDUAL_ALGORITHM_PARAM_GRIDS.items():
        pipeline = Pipeline(
            steps=[("preprocess", _build_preprocessor()), ("classifier", clone(estimator))]
        )
        if param_grid:
            search = GridSearchCV(
                pipeline, param_grid, cv=cv_folds, scoring="f1_macro", n_jobs=1,
            )
            search.fit(x_train, y_train)
            best_pipeline = search.best_estimator_
            best_params = {
                key.replace("classifier__", ""): value for key, value in search.best_params_.items()
            }
            cv_f1_macro = float(search.best_score_)
        else:
            best_pipeline = pipeline.fit(x_train, y_train)
            best_params = {}
            cv_f1_macro = None

        predictions = best_pipeline.predict(x_test)
        results[name] = {
            # Valores crus (não convertidos para string) para que
            # build_individual_pipeline consiga reaplicá-los diretamente via
            # set_params ao reconstruir o modelo vencedor.
            "best_params": best_params,
            "cv_f1_macro": cv_f1_macro,
            **_classification_metrics(y_test, predictions, labels),
            "n_train": int(len(x_train)),
            "n_test": int(len(x_test)),
        }
    return results


# Comitês homogêneos (Seção 3.5/4.3): várias árvores combinadas pela mesma
# estratégia-base. Random Forest = bagging (árvores independentes em amostras
# bootstrap com subconjuntos aleatórios de atributos, combinadas por voto).
# Gradient Boosting = boosting (árvores sequenciais, cada uma ajustando o
# resíduo da anterior, combinadas pela soma ponderada pela taxa de
# aprendizado). n_estimators fica fixo para manter a busca de hiperparâmetros
# em tempo razoável; os demais hiperparâmetros são buscados por GridSearchCV.
HOMOGENEOUS_COMMITTEE_PARAM_GRIDS: dict[str, tuple[Any, dict[str, list[Any]]]] = {
    "random_forest": (
        RandomForestClassifier(
            n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1,
        ),
        {
            "classifier__max_depth": [8, None],
            "classifier__min_samples_leaf": [1, 5],
        },
    ),
    "gradient_boosting": (
        GradientBoostingClassifier(n_estimators=150, max_depth=3, random_state=42),
        {
            "classifier__learning_rate": [0.05, 0.1],
            "classifier__min_samples_leaf": [5, 20],
        },
    ),
}


def evaluate_homogeneous_committees(
    data: pd.DataFrame, random_state: int = 42, cv_folds: int = 3
) -> dict[str, dict[str, Any]]:
    """Compara Random Forest e Gradient Boosting (comitês homogêneos de árvores)
    à baseline e aos algoritmos individuais, na mesma divisão treino/teste e
    com a mesma estratégia de busca de hiperparâmetros (GridSearchCV) da
    Seção 3.4.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    results: dict[str, dict[str, Any]] = {}
    for name, (estimator, param_grid) in HOMOGENEOUS_COMMITTEE_PARAM_GRIDS.items():
        pipeline = Pipeline(
            steps=[("preprocess", _build_preprocessor()), ("classifier", clone(estimator))]
        )
        search = GridSearchCV(
            pipeline, param_grid, cv=cv_folds, scoring="f1_macro", n_jobs=1,
        )
        search.fit(x_train, y_train)
        best_pipeline = search.best_estimator_
        best_params = {
            key.replace("classifier__", ""): value for key, value in search.best_params_.items()
        }
        predictions = best_pipeline.predict(x_test)
        results[name] = {
            "n_estimators": estimator.get_params()["n_estimators"],
            # Valores crus (não convertidos para string), ver comentário
            # equivalente em evaluate_individual_algorithms.
            "best_params": best_params,
            "cv_f1_macro": float(search.best_score_),
            **_classification_metrics(y_test, predictions, labels),
            "n_train": int(len(x_train)),
            "n_test": int(len(x_test)),
        }
    return results


def build_individual_pipeline(name: str, params: dict[str, Any] | None = None) -> Pipeline:
    """Reconstrói o Pipeline de um algoritmo individual (ver
    INDIVIDUAL_ALGORITHM_PARAM_GRIDS) com os hiperparâmetros vencedores da
    busca - usada pelos scripts para reajustar e chamar predict_proba no
    modelo vencedor sem repetir o GridSearchCV.
    """

    estimator, _ = INDIVIDUAL_ALGORITHM_PARAM_GRIDS[name]
    estimator = clone(estimator)
    if params:
        estimator.set_params(**params)
    return Pipeline(steps=[("preprocess", _build_preprocessor()), ("classifier", estimator)])


def build_homogeneous_pipeline(name: str, params: dict[str, Any] | None = None) -> Pipeline:
    """Equivalente a build_individual_pipeline para os comitês homogêneos
    (ver HOMOGENEOUS_COMMITTEE_PARAM_GRIDS)."""

    estimator, _ = HOMOGENEOUS_COMMITTEE_PARAM_GRIDS[name]
    estimator = clone(estimator)
    if params:
        estimator.set_params(**params)
    return Pipeline(steps=[("preprocess", _build_preprocessor()), ("classifier", estimator)])


def build_voting_pipeline(weights: dict[str, float] | None) -> Pipeline:
    """Reconstrói o Pipeline do comitê heterogêneo (VotingClassifier) com uma
    das estratégias de peso de evaluate_heterogeneous_committee."""

    estimator_names = [name for name, _ in _heterogeneous_estimators()]
    weight_list = None if weights is None else [weights[name] for name in estimator_names]
    return Pipeline(
        steps=[
            ("preprocess", _build_preprocessor()),
            (
                "classifier",
                VotingClassifier(
                    estimators=_heterogeneous_estimators(), voting="soft", weights=weight_list,
                ),
            ),
        ]
    )


def _heterogeneous_estimators() -> list[tuple[str, Any]]:
    """Os quatro algoritmos individuais (Seção 3.4), já com os hiperparâmetros
    escolhidos por GridSearchCV naquela seção - fixos aqui para não repetir a
    busca; se a grade de INDIVIDUAL_ALGORITHM_PARAM_GRIDS mudar, estes valores
    devem ser atualizados junto. Reusados tanto pelo comitê heterogêneo
    (votação) quanto pelo comitê de stacking.
    """

    return [
        (
            "regressao_logistica",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        ),
        (
            "arvore_decisao",
            DecisionTreeClassifier(
                max_depth=6, min_samples_leaf=20, class_weight="balanced", random_state=42,
            ),
        ),
        ("knn", KNeighborsClassifier(n_neighbors=41, weights="distance")),
        (
            "rede_neural_mlp",
            MLPClassifier(
                hidden_layer_sizes=(32,), alpha=1e-3, max_iter=200, early_stopping=True, random_state=42,
            ),
        ),
    ]


def evaluate_heterogeneous_committee(
    data: pd.DataFrame, individual_results: dict[str, dict[str, Any]], random_state: int = 42
) -> dict[str, dict[str, Any]]:
    """Combina os quatro algoritmos individuais em um comitê heterogêneo (VotingClassifier).

    A votação é "soft" (combina as probabilidades previstas por cada
    algoritmo, não só a classe vencedora) para que o comitê também exponha
    predict_proba. Testa duas estratégias de combinação: pesos iguais (média
    simples das probabilidades) e pesos proporcionais ao F1 macro de cada
    algoritmo no teste individual (individual_results, Seção 4.2), dando mais
    peso aos algoritmos mais precisos.
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    estimator_names = [name for name, _ in _heterogeneous_estimators()]
    f1_weights = [individual_results[name]["f1_macro"] for name in estimator_names]

    results: dict[str, dict[str, Any]] = {}
    for strategy, weights in (("pesos_iguais", None), ("pesos_por_f1_macro", f1_weights)):
        pipeline = Pipeline(
            steps=[
                ("preprocess", _build_preprocessor()),
                (
                    "classifier",
                    VotingClassifier(
                        estimators=_heterogeneous_estimators(), voting="soft", weights=weights,
                    ),
                ),
            ]
        )
        pipeline.fit(x_train, y_train)
        predictions = pipeline.predict(x_test)
        results[strategy] = {
            "weights": None if weights is None else dict(zip(estimator_names, (round(w, 4) for w in weights))),
            **_classification_metrics(y_test, predictions, labels),
            "n_train": int(len(x_train)),
            "n_test": int(len(x_test)),
        }
    return results


def build_stacking_pipeline(passthrough: bool, random_state: int = 42) -> Pipeline:
    """Monta o Pipeline completo (pré-processamento + StackingClassifier).

    Exposta separadamente de evaluate_stacking_committee para que os scripts
    possam reajustar e chamar predict_proba na estratégia vencedora sem
    duplicar a definição do estimador.
    """

    return Pipeline(
        steps=[
            ("preprocess", _build_preprocessor()),
            (
                "classifier",
                StackingClassifier(
                    estimators=_heterogeneous_estimators(),
                    final_estimator=LogisticRegression(
                        max_iter=1000, class_weight="balanced", random_state=random_state,
                    ),
                    stack_method="predict_proba",
                    passthrough=passthrough,
                    cv=3,
                ),
            ),
        ]
    )


def evaluate_stacking_committee(
    data: pd.DataFrame, random_state: int = 42
) -> dict[str, dict[str, Any]]:
    """Combina os quatro algoritmos individuais com stacking (StackingClassifier).

    Diferente da votação, o stacking treina um meta-modelo (regressão
    logística) sobre as probabilidades previstas pelos quatro algoritmos-base
    em validação cruzada interna (stack_method="predict_proba"), aprendendo a
    combiná-las em vez de usar pesos fixos. Testa duas variações: o
    meta-modelo vendo só as probabilidades dos algoritmos-base
    (passthrough=False) e vendo também as features originais pré-processadas
    (passthrough=True).
    """

    features, target = data[MODEL_FEATURE_COLUMNS], data[TARGET_COLUMN]
    labels = labels_present(target)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state, stratify=target,
    )

    results: dict[str, dict[str, Any]] = {}
    for strategy, passthrough in (("sem_passthrough", False), ("com_passthrough", True)):
        pipeline = build_stacking_pipeline(passthrough, random_state=random_state)
        pipeline.fit(x_train, y_train)
        predictions = pipeline.predict(x_test)
        results[strategy] = {
            **_classification_metrics(y_test, predictions, labels),
            "n_train": int(len(x_train)),
            "n_test": int(len(x_test)),
        }
    return results
