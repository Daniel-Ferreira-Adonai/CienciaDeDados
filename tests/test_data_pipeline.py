import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    OUTCOME_COLUMNS, TARGET_COLUMN, load_additional_class_examples, load_vehicle_person_features,
    prepare_modeling_data,
)


class DataPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        # Fixture pequena que reproduz os casos importantes da base real:
        # rótulo ausente, decimal com vírgula e variáveis de desfecho.
        self.data = pd.DataFrame(
            {
                "classificacao_acidente": [pd.NA, "Sem Vítimas", "Com Vítimas Feridas"],
                "dia_semana": ["quinta-feira"] * 3,
                "horario": ["04:04:00", "12:30:00", "18:45:00"],
                "causa_acidente": ["Causa A"] * 3,
                "tipo_acidente": ["Tipo A"] * 3,
                "fase_dia": ["Pleno dia"] * 3,
                "condicao_metereologica": ["Céu claro"] * 3,
                "tipo_pista": ["Simples"] * 3,
                "tracado_via": ["Reta"] * 3,
                "uso_solo": ["Rural"] * 3,
                "br": ["101", "101", "222"],
                "km": ["146,1", "20", "393,4"],
                "veiculos": [2, 1, 3],
                "pessoas": [3, 1, 4],
                "mortos": [1, 0, 0],
                "feridos": [0, 0, 2],
                "feridos_leves": [0, 0, 2],
                "feridos_graves": [0, 0, 0],
                "ilesos": [2, 1, 2],
                "ignorados": [0, 0, 0],
            }
        )

    def test_missing_target_is_derived_from_outcomes(self) -> None:
        modeling = prepare_modeling_data(self.data)
        self.assertEqual(modeling[TARGET_COLUMN].tolist()[0], "Com Vítimas Fatais")

    def test_decimal_comma_is_preserved_as_numeric(self) -> None:
        modeling = prepare_modeling_data(self.data)
        self.assertAlmostEqual(modeling["km"].iloc[0], 146.1)
        self.assertEqual(modeling["hora"].tolist(), [4, 12, 18])

    def test_outcome_columns_do_not_enter_modeling_data(self) -> None:
        # Esta proteção evita que o modelo receba informações descobertas
        # somente depois do acidente.
        modeling = prepare_modeling_data(self.data)
        self.assertTrue(set(OUTCOME_COLUMNS).isdisjoint(modeling.columns))
        self.assertEqual(len(modeling), 3)


class LoadAdditionalClassExamplesTests(unittest.TestCase):
    def test_filters_only_requested_class_across_files(self) -> None:
        # Mesmo esquema de read_raw_data (cp1252, separador ";"), simulando
        # um arquivo de outro ano (Seção 3.2 - aumento com dados reais).
        rows = pd.DataFrame(
            {
                "id": [1, 2, 3],
                "classificacao_acidente": ["Sem Vítimas", "Com Vítimas Fatais", "Com Vítimas Fatais"],
                "dia_semana": ["quinta-feira"] * 3,
                "horario": ["04:04:00", "12:30:00", "18:45:00"],
                "causa_acidente": ["Causa A"] * 3,
                "tipo_acidente": ["Tipo A"] * 3,
                "fase_dia": ["Pleno dia"] * 3,
                "condicao_metereologica": ["Céu claro"] * 3,
                "tipo_pista": ["Simples"] * 3,
                "tracado_via": ["Reta"] * 3,
                "uso_solo": ["Rural"] * 3,
                "br": ["101", "101", "222"],
                "km": ["146,1", "20", "393,4"],
                "veiculos": [2, 1, 3],
                "pessoas": [3, 1, 4],
                "mortos": [0, 1, 1],
                "feridos": [0, 0, 0],
                "feridos_leves": [0, 0, 0],
                "feridos_graves": [0, 0, 0],
                "ilesos": [1, 0, 0],
                "ignorados": [0, 0, 0],
            }
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "datatranXXXX.csv"
            rows.to_csv(path, sep=";", encoding="cp1252", index=False)

            result = load_additional_class_examples([path], "Com Vítimas Fatais")

        self.assertEqual(len(result), 2)
        self.assertTrue((result[TARGET_COLUMN] == "Com Vítimas Fatais").all())


class LoadVehiclePersonFeaturesTests(unittest.TestCase):
    def test_aggregates_by_accident_id(self) -> None:
        # Simula o esquema "Agrupados por Pessoa": uma linha por pessoa,
        # repetindo o id do acidente (Seção 3.2).
        rows = pd.DataFrame(
            {
                "id": [1, 1, 2],
                "idade": [30, "2025", 40],  # "2025" simula erro de digitação
                "ano_fabricacao_veiculo": [2010, 2010, 0],  # 0 simula ausência
                "tipo_veiculo": ["Motocicleta", "Automóvel", "Automóvel"],
                "tipo_envolvido": ["Condutor", "Passageiro", "Pedestre"],
            }
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "acidentesXXXX.csv"
            rows.to_csv(path, sep=";", encoding="cp1252", index=False)

            result = load_vehicle_person_features(path)

        result = result.set_index("id")
        self.assertEqual(result.loc[1, "idade_media"], 30)  # "2025" descartado
        self.assertEqual(result.loc[1, "moto_envolvida"], 1)
        self.assertEqual(result.loc[1, "pedestre_envolvido"], 0)
        self.assertEqual(result.loc[2, "moto_envolvida"], 0)
        self.assertEqual(result.loc[2, "pedestre_envolvido"], 1)
        self.assertTrue(pd.isna(result.loc[2, "ano_fabricacao_medio"]))  # 0 descartado


if __name__ == "__main__":
    unittest.main()
