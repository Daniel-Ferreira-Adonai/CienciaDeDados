"""Teste de generalização real (Seção 4.3.3): treina o Random Forest com
atributos de veículo/pessoa só em 2026, calibra o limiar de decisão da
classe fatal usando uma validação separada do teste (nunca olhando o
teste), e aplica o mesmo modelo - sem nenhum reajuste - aos anos inteiros
de 2024 e 2025 (todas as classes, nunca usados no treino nem na validação).

Isso responde à pergunta "o modelo generaliza de verdade, ou só decorou o
teste de 2026?" com o teste mais rigoroso disponível sem esperar um ano
futuro acontecer.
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

from src.data_pipeline import (
    load_vehicle_person_features, prepare_modeling_data, read_raw_data, save_json,
)
from src.modeling import evaluate_out_of_time_generalization


def _with_vehicle_features(datatran_path: Path, pessoas_path: Path) -> pd.DataFrame:
    raw = read_raw_data(datatran_path)
    modeling = prepare_modeling_data(raw)
    modeling = modeling.copy()
    modeling["id"] = raw.loc[modeling.index, "id"]
    vehicle = load_vehicle_person_features(pessoas_path)
    merged = modeling.merge(vehicle, on="id", how="left").drop(columns="id")
    return merged


def _save_figure(results: dict, figures_dir: Path) -> None:
    limiar = f"limiar_{results['limiar_escolhido_na_validacao']:.2f}"
    cenarios = ["teste_2026_mesma_epoca", "ano_inteiro_2024", "ano_inteiro_2025"]
    labels_pt = ["Teste 2026\n(mesma época)", "2024 inteiro\n(nunca visto)", "2025 inteiro\n(nunca visto)"]
    argmax_vals = [results["avaliacao"][c]["argmax_padrao"]["f1_macro"] for c in cenarios]
    limiar_vals = [results["avaliacao"][c][limiar]["f1_macro"] for c in cenarios]

    x = np.arange(len(cenarios))
    width = 0.32
    figure, axis = plt.subplots(figsize=(8.5, 5.2))
    bars1 = axis.bar(x - width / 2, argmax_vals, width, label="Argmax padrão", color="#9aa3ad")
    bars2 = axis.bar(
        x + width / 2, limiar_vals, width,
        label=f"Limiar {results['limiar_escolhido_na_validacao']:.2f} (calibrado só na validação)",
        color="#4a8f65",
    )
    for bars in (bars1, bars2):
        for bar in bars:
            height = bar.get_height()
            axis.annotate(
                f"{height:.4f}", (bar.get_x() + bar.get_width() / 2, height),
                textcoords="offset points", xytext=(0, 4), ha="center", fontsize=9,
            )
    axis.set_xticks(x, labels_pt)
    axis.set_ylabel("F1 macro")
    axis.set_ylim(0, 0.75)
    axis.set_title("Modelo treinado só com 60% de 2026 - testado em anos inteiros nunca vistos")
    axis.legend(fontsize=9, loc="lower right")
    figure.tight_layout()
    figure.savefig(figures_dir / "generalizacao_outros_anos.png", dpi=180, bbox_inches="tight")
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()

    metrics_dir = args.output_dir / "metrics"
    figures_dir = args.output_dir / "figures"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    print("Preparando 2026 (treino/validação/teste) com atributos de veículo/pessoa...")
    merged_2026 = _with_vehicle_features(args.raw_dir / "datatran2026.csv", args.raw_dir / "acidentes2026.csv")

    print("Preparando 2024 e 2025 INTEIROS (todas as classes, nunca usados no treino)...")
    merged_2024 = _with_vehicle_features(args.raw_dir / "datatran2024.csv", args.raw_dir / "acidentes2024.csv")
    merged_2025 = _with_vehicle_features(args.raw_dir / "datatran2025.csv", args.raw_dir / "acidentes2025.csv")

    best_params = json.loads(
        (metrics_dir / "homogeneous_committees.json").read_text(encoding="utf-8")
    )["random_forest"]["best_params"]
    rf = RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1, **best_params)

    thresholds = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]
    print("Treinando (só 2026), calibrando limiar na validação e avaliando em 2024/2025 inteiros...")
    results = evaluate_out_of_time_generalization(
        merged_2026,
        {"ano_inteiro_2024": merged_2024, "ano_inteiro_2025": merged_2025},
        rf,
        thresholds,
    )
    save_json(results, metrics_dir / "generalizacao_outros_anos.json")
    _save_figure(results, figures_dir)

    print(f"\nLimiar escolhido só na validação (sem olhar nenhum teste): {results['limiar_escolhido_na_validacao']:.2f}")
    chave_limiar = f"limiar_{results['limiar_escolhido_na_validacao']:.2f}"
    rows = []
    for nome, avaliacao in results["avaliacao"].items():
        for estrategia in ("argmax_padrao", chave_limiar):
            metricas = avaliacao[estrategia]
            rows.append(
                {
                    "cenario": nome,
                    "estrategia": estrategia,
                    "n": avaliacao["n"],
                    "accuracy": round(metricas["accuracy"], 4),
                    "balanced_accuracy": round(metricas["balanced_accuracy"], 4),
                    "f1_macro": round(metricas["f1_macro"], 4),
                }
            )
    summary = pd.DataFrame(rows)
    summary.to_csv(metrics_dir / "generalizacao_outros_anos.csv", index=False, encoding="utf-8")
    print()
    print(summary.to_string(index=False))
    print(f"\nResultados salvos em: {metrics_dir}")


if __name__ == "__main__":
    main()
