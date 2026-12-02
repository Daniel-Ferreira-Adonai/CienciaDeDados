"""Importância por permutação dos atributos no melhor modelo (Seção 4.3).

Mede, no modelo vencedor (Random Forest, results/metrics/homogeneous_committees.json),
quanto o F1 macro piora no conjunto de teste ao embaralhar cada atributo
original por vez - diferente da correlação univariada da EDA (Seção 4.1),
considera interações entre atributos e mede o efeito direto no modelo já
treinado, não apenas uma associação bruta com o alvo.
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

from sklearn.model_selection import train_test_split

from src.data_pipeline import MODEL_FEATURE_COLUMNS, TARGET_COLUMN, prepare_modeling_data, read_raw_data, save_json
from src.modeling import build_homogeneous_pipeline, compute_permutation_importance


def _save_figure(importances: dict, figures_dir: Path, top_n: int = 10) -> pd.DataFrame:
    summary = pd.DataFrame(importances).T.sort_values("mean", ascending=False).head(top_n)

    figure, axis = plt.subplots(figsize=(8, 5))
    bars = axis.barh(summary.index[::-1], summary["mean"][::-1], xerr=summary["std"][::-1], color="#4a8f65")
    axis.set_title(f"Importância por permutação dos {top_n} atributos mais relevantes (Random Forest)")
    axis.set_xlabel("Queda no F1 macro ao embaralhar o atributo (importância)")
    figure.tight_layout()
    figure.savefig(figures_dir / "importancia_permutacao.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, default=ROOT / "data" / "raw" / "datatran2026.csv",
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

    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]

    features, target = modeling[MODEL_FEATURE_COLUMNS], modeling[TARGET_COLUMN]
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=42, stratify=target,
    )

    print(f"Treinando Random Forest ({best_params}) para calcular a importância por permutação...")
    pipeline = build_homogeneous_pipeline("random_forest", best_params)
    pipeline.fit(x_train, y_train)

    print("Calculando importância por permutação no conjunto de teste (10 repetições)...")
    importances = compute_permutation_importance(pipeline, x_test, y_test)
    save_json(importances, metrics_dir / "importancia_permutacao.json")

    summary = _save_figure(importances, figures_dir)
    print(summary.round(4).to_string())
    print(f"\nResultados salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
