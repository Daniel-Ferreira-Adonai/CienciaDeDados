"""Leitura, validação e preparação da base de acidentes da PRF.

As funções deste módulo mantêm a separação entre dados brutos, usados para
auditoria e derivação do alvo, e dados de modelagem, que não carregam colunas
de desfecho e, portanto, evitam vazamento de dados.
"""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd

# Colunas usadas em etapas diferentes do projeto. A distinção entre as
# features brutas e as features de modelagem ajuda a evitar leakage acidental.
# O alvo é a classificação publicada pela PRF em 3 categorias; ver LABELS e
# _derive_target para o tratamento de rótulos ausentes.
TARGET_COLUMN = "classificacao_acidente"
# Ordem por gravidade crescente (não alfabética), reusada em src/modeling.py
# e nos scripts para manter classes, matrizes de confusão e colunas de
# probabilidade sempre na mesma ordem.
TARGET_CLASS_ORDER = ["Sem Vítimas", "Com Vítimas Feridas", "Com Vítimas Fatais"]
RAW_FEATURE_COLUMNS = [
    "dia_semana", "horario", "causa_acidente", "tipo_acidente", "fase_dia",
    "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "br",
    "km", "veiculos", "pessoas",
]
# tracado_via chega como combinações livres separadas por ";" (ex.: "Aclive;Reta"
# e "Reta;Aclive" contam como categorias distintas), com 432 valores únicos em
# 33.694 linhas e 200 deles aparecendo uma única vez - one-hot nessa coluna
# criaria centenas de colunas esparsas e categorias nunca vistas no treino.
# Mafort e Kappel (2025) resolveram o mesmo problema na variável equivalente
# decompondo-a em atributos derivados; aqui cada característica física vira
# uma coluna binária própria, o que também remove a sensibilidade à ordem.
TRACADO_TOKEN_COLUMNS: dict[str, str] = {
    "Reta": "tracado_reta",
    "Curva": "tracado_curva",
    "Aclive": "tracado_aclive",
    "Declive": "tracado_declive",
    "Interseção de Vias": "tracado_intersecao",
    "Retorno Regulamentado": "tracado_retorno_regulamentado",
    "Rotatória": "tracado_rotatoria",
    "Em Obras": "tracado_em_obras",
    "Viaduto": "tracado_viaduto",
    "Ponte": "tracado_ponte",
    "Desvio Temporário": "tracado_desvio_temporario",
    "Túnel": "tracado_tunel",
}
TRACADO_FLAG_COLUMNS = list(TRACADO_TOKEN_COLUMNS.values())
MODEL_FEATURE_COLUMNS = [
    "dia_semana", "hora", "causa_acidente", "tipo_acidente", "fase_dia",
    "condicao_metereologica", "tipo_pista", "uso_solo", "br",
    "km", "veiculos", "pessoas", *TRACADO_FLAG_COLUMNS,
]
OUTCOME_COLUMNS = [
    "mortos", "feridos", "feridos_leves", "feridos_graves", "ilesos", "ignorados",
]
# Estas colunas são obrigatórias para garantir que a base recebida tem o
# mesmo esquema usado pela equipe nos experimentos.
REQUIRED_COLUMNS = ["id", TARGET_COLUMN, *RAW_FEATURE_COLUMNS, *OUTCOME_COLUMNS]
# Atributos categóricos de baixa cardinalidade (até ~17 categorias) recebem
# one-hot; causa_acidente (69 categorias) e br (110 categorias) têm cardinalidade
# alta demais para one-hot sem gerar colunas extremamente esparsas, por isso
# usam codificação por média do alvo (ver CATEGORICAL_HIGH_CARDINALITY_COLUMNS
# em src/modeling.py).
CATEGORICAL_LOW_CARDINALITY_COLUMNS = [
    "dia_semana", "tipo_acidente", "fase_dia", "condicao_metereologica", "tipo_pista", "uso_solo",
]
CATEGORICAL_HIGH_CARDINALITY_COLUMNS = ["causa_acidente", "br"]
CATEGORICAL_COLUMNS = [*CATEGORICAL_LOW_CARDINALITY_COLUMNS, *CATEGORICAL_HIGH_CARDINALITY_COLUMNS]
NUMERIC_COLUMNS = ["hora", "km", "veiculos", "pessoas"]


def read_raw_data(path: str | Path) -> pd.DataFrame:
    """Lê a base PRF e confirma a presença do esquema mínimo esperado."""

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Base não encontrada em {path}. Consulte data/raw/README.md."
        )

    last_error: Exception | None = None
    # O arquivo disponibilizado pela PRF usa cp1252 e separador ';'. As outras
    # codificações deixam o leitor preparado para uma futura versão da fonte.
    for encoding in ("cp1252", "latin1", "utf-8-sig"):
        try:
            data = pd.read_csv(
                path, sep=";", encoding=encoding,
                na_values=["NA", "N/A", "NULL", ""], keep_default_na=True,
            )
            break
        except UnicodeDecodeError as error:
            last_error = error
    else:
        raise ValueError(f"Não foi possível decodificar {path}: {last_error}")

    # Falhar cedo é melhor do que produzir métricas com colunas trocadas ou
    # ausentes sem que a equipe perceba.
    missing = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {missing}")

    for column in data.select_dtypes(include="object").columns:
        data[column] = data[column].astype("string").str.strip()
    return data


def _numeric(data: pd.DataFrame, column: str) -> pd.Series:
    # A coluna km possui valores como "146,1". A troca da vírgula preserva o
    # valor decimal antes da conversão para número.
    values = data[column].astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(values, errors="coerce")


def _normalise_label(value: Any) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip().casefold()
    return "".join(
        char
        for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )


LABELS = {
    "sem vitimas": "Sem Vítimas",
    "com vitimas feridas": "Com Vítimas Feridas",
    "com vitimas fatais": "Com Vítimas Fatais",
}


def _derive_target(data: pd.DataFrame) -> pd.Series:
    """Deriva o alvo apenas para registros sem classificação publicada."""

    deaths = _numeric(data, "mortos")
    injured = _numeric(data, "feridos")
    derived = pd.Series(pd.NA, index=data.index, dtype="string")
    # Em caso de conflito, fatalidade tem precedência sobre ferimento; depois
    # vêm acidentes com feridos e, por fim, acidentes sem vítimas.
    derived.loc[deaths.gt(0)] = "Com Vítimas Fatais"
    derived.loc[deaths.fillna(0).eq(0) & injured.gt(0)] = "Com Vítimas Feridas"
    derived.loc[deaths.fillna(0).eq(0) & injured.fillna(0).eq(0)] = "Sem Vítimas"
    return derived


def prepare_modeling_data(data: pd.DataFrame) -> pd.DataFrame:
    """Cria a tabela de modelagem sem variáveis de desfecho.

    O horário é convertido em hora inteira para não transformar cada minuto em
    uma categoria independente. `br` permanece categórica, pois representa o
    código da rodovia, não uma grandeza contínua. `tracado_via` é decomposta em
    colunas binárias (uma por característica da via) em vez de usada como uma
    única categórica de alta cardinalidade.
    """

    prepared = data.copy()
    # A classificação publicada é a fonte principal. Só usamos os desfechos
    # para preencher um rótulo ausente, nunca como entrada do modelo.
    published = prepared[TARGET_COLUMN].map(_normalise_label).map(LABELS)
    prepared[TARGET_COLUMN] = published.fillna(_derive_target(prepared)).astype("string")
    prepared["hora"] = pd.to_datetime(
        prepared["horario"], format="%H:%M:%S", errors="coerce"
    ).dt.hour
    # Conversões explícitas evitam que números sejam tratados como texto pelo
    # estimador e permitem que o pipeline faça a imputação corretamente.
    for column in ("km", "veiculos", "pessoas"):
        prepared[column] = _numeric(prepared, column)
    prepared["br"] = prepared["br"].astype("string")
    for token, column in TRACADO_TOKEN_COLUMNS.items():
        prepared[column] = prepared["tracado_via"].astype("string").str.contains(
            token, regex=False, na=False
        ).astype("int64")

    # A seleção explícita é a principal barreira contra o vazamento das
    # colunas de desfecho (mortos, feridos, ilesos etc.).
    modeling = prepared[[*MODEL_FEATURE_COLUMNS, TARGET_COLUMN]].copy()
    return modeling.dropna(subset=[TARGET_COLUMN])


def load_additional_class_examples(
    paths: list[str | Path], target_class: str,
) -> pd.DataFrame:
    """Carrega acidentes de outros anos/arquivos e filtra só uma classe.

    Usado para testar balanceamento com exemplos reais de anos anteriores
    (em vez de exemplos sintéticos, como o SMOTE) - a classe rara de
    interesse (ex.: "Com Vítimas Fatais") é a mesma em todos os anos, pois a
    PRF mantém o mesmo esquema (Seção 3.1 do relatório). O chamador deve
    garantir que essas linhas só entrem no conjunto de treino, nunca no
    teste, para não inflar artificialmente a avaliação.
    """

    frames = []
    for path in paths:
        raw = read_raw_data(path)
        modeling = prepare_modeling_data(raw)
        frames.append(modeling[modeling[TARGET_COLUMN] == target_class])
    return pd.concat(frames, ignore_index=True)


# Colunas de atributos de veículo/pessoa testadas na Seção 3.2 (achado do
# Scholz e Pinheiro, 2023, Seção 2.7: atributos de veículo foram os que mais
# melhoraram a capacidade preditiva, entre os três cenários testados por
# eles). Só existem no arquivo "Agrupados por Pessoa" da PRF, não no
# "Por Ocorrência" (datatranAAAA.csv) usado no restante do projeto.
VEHICLE_PERSON_FEATURE_COLUMNS = [
    "idade_media", "ano_fabricacao_medio", "moto_envolvida", "pedestre_envolvido",
]
# Tipos de veículo de duas rodas motorizadas (Seção 2.7: Scholz e Pinheiro e
# Yap et al. encontraram a presença de motocicleta como o atributo de
# veículo mais decisivo para a gravidade).
_MOTORCYCLE_VEHICLE_TYPES = {"Motocicleta", "Motoneta", "Ciclomotor"}


def load_vehicle_person_features(path: str | Path) -> pd.DataFrame:
    """Agrega o arquivo "Agrupados por Pessoa" da PRF por acidente (Seção
    3.2), extraindo atributos de veículo e pessoa indisponíveis no arquivo
    "Por Ocorrência" usado no restante do projeto: idade média dos
    envolvidos, ano médio de fabricação dos veículos, e se havia moto ou
    pedestre envolvido - os atributos que Scholz e Pinheiro (2023, Seção
    2.7) encontraram mais relevantes para a gravidade.

    Este arquivo tem uma linha por pessoa envolvida (podendo repetir o `id`
    do acidente várias vezes), esquema diferente do "Por Ocorrência" e por
    isso não passa por read_raw_data/prepare_modeling_data.
    """

    people = pd.read_csv(
        path, sep=";", encoding="cp1252",
        na_values=["NA", "N/A", "NULL", ""], keep_default_na=True, low_memory=False,
    )

    # idade e ano de fabricação têm erros de digitação óbvios na base bruta
    # (ex.: idade = 2025); valores fora de uma faixa plausível são tratados
    # como ausentes, igual à imputação pela mediana do restante do pipeline.
    idade = pd.to_numeric(people["idade"], errors="coerce")
    idade = idade.where(idade.between(0, 110))
    ano_fabricacao = pd.to_numeric(people["ano_fabricacao_veiculo"], errors="coerce")
    ano_fabricacao = ano_fabricacao.where(ano_fabricacao.between(1950, 2026))

    tipo_veiculo = people["tipo_veiculo"].astype("string").str.strip()
    tipo_envolvido = people["tipo_envolvido"].astype("string").str.strip()

    per_person = pd.DataFrame(
        {
            "id": people["id"],
            "idade": idade,
            "ano_fabricacao_veiculo": ano_fabricacao,
            "moto": tipo_veiculo.isin(_MOTORCYCLE_VEHICLE_TYPES).fillna(False).astype("int64"),
            "pedestre": tipo_envolvido.eq("Pedestre").fillna(False).astype("int64"),
        }
    )
    aggregated = per_person.groupby("id", as_index=False).agg(
        idade_media=("idade", "mean"),
        ano_fabricacao_medio=("ano_fabricacao_veiculo", "mean"),
        moto_envolvida=("moto", "max"),
        pedestre_envolvido=("pedestre", "max"),
    )
    return aggregated


def profile_dataset(data: pd.DataFrame) -> dict[str, Any]:
    """Produz um perfil serializável para documentação e auditoria."""

    dates = pd.to_datetime(data["data_inversa"], errors="coerce")
    numeric = data.assign(
        km=_numeric(data, "km"), veiculos=_numeric(data, "veiculos"),
        pessoas=_numeric(data, "pessoas"),
    )
    numeric_summary: dict[str, dict[str, float | int | None]] = {}
    for column in ("km", "veiculos", "pessoas"):
        series = numeric[column].dropna()
        numeric_summary[column] = {
            "min": float(series.min()) if not series.empty else None,
            "max": float(series.max()) if not series.empty else None,
            "mean": float(series.mean()) if not series.empty else None,
            "missing": int(numeric[column].isna().sum()),
        }

    # O perfil usa o mesmo tratamento do treinamento para que as contagens do
    # relatório representem exatamente a base que chegará ao modelo.
    target = prepare_modeling_data(data)[TARGET_COLUMN]
    return {
        "rows": int(len(data)), "columns": int(len(data.columns)),
        "column_names": list(data.columns),
        "date_min": dates.min().date().isoformat() if dates.notna().any() else None,
        "date_max": dates.max().date().isoformat() if dates.notna().any() else None,
        "duplicate_rows": int(data.duplicated().sum()),
        "duplicate_ids": int(data["id"].duplicated().sum()),
        "missing_values": {
            column: int(value) for column, value in data.isna().sum().items() if value
        },
        "target_distribution": {
            str(label): int(value) for label, value in target.value_counts().items()
        },
        "numeric_summary": numeric_summary,
        "model_features": MODEL_FEATURE_COLUMNS,
        "excluded_outcome_columns": OUTCOME_COLUMNS,
    }


def save_json(payload: dict[str, Any], path: str | Path) -> None:
    """Salva JSON com UTF-8 e formatação adequada para revisão no Git."""

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_modeling_data(data: pd.DataFrame, path: str | Path) -> None:
    """Salva a base derivada; o .gitignore impede versionar CSVs gerados."""

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output, index=False, encoding="utf-8")
