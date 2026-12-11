"""Train and compare Random Forest and XGBoost on a prepared cell-level dataset.

Expected target: 1 when a cell changed from non-urban to urban during the
five-year observation window; otherwise 0. Features must be measured at the
beginning of that window to avoid temporal leakage.
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
METADATA_PATH = ARTIFACTS / "model_metadata.json"
DEFAULT_EXCLUDED = {"cell_id", "grid_id", "year", "observation_year", "spatial_group"}


def split_data(
    frame: pd.DataFrame,
    target: str,
    group_column: str | None,
    time_column: str | None,
):
    """Holdout temporal e, quando disponível, também espacial."""
    if time_column and time_column in frame.columns:
        years = sorted(frame[time_column].dropna().unique().tolist())
        if len(years) < 2:
            raise ValueError(
                f"A validação temporal exige pelo menos dois períodos em '{time_column}'."
            )
        latest_year = years[-1]
        latest = frame[frame[time_column] == latest_year].copy()
        historical = frame[frame[time_column] < latest_year].copy()

        if group_column:
            if group_column not in frame.columns:
                raise ValueError(f"Coluna de agrupamento não encontrada: {group_column}")
            splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
            _, heldout_idx = next(
                splitter.split(latest, latest[target], groups=latest[group_column])
            )
            heldout_groups = set(latest.iloc[heldout_idx][group_column].unique())
            test = latest[latest[group_column].isin(heldout_groups)].copy()
            train = historical[~historical[group_column].isin(heldout_groups)].copy()
            strategy = "temporal_and_spatial_holdout"
        else:
            warnings.warn(
                "Validação temporal sem bloqueio espacial; regiões próximas podem "
                "compartilhar padrões entre treino e teste.",
                stacklevel=2,
            )
            train, test = historical, latest
            strategy = "temporal_holdout"

        if train.empty or test.empty:
            raise ValueError("A divisão temporal/espacial produziu treino ou teste vazio.")
        if train[target].nunique() < 2 or test[target].nunique() < 2:
            raise ValueError(
                "Treino e teste precisam conter as classes 0 e 1. "
                "Revise os períodos históricos ou o tamanho dos grupos espaciais."
            )
        return train, test, strategy

    if group_column:
        if group_column not in frame.columns:
            raise ValueError(f"Coluna de agrupamento não encontrada: {group_column}")
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        train_idx, test_idx = next(
            splitter.split(frame, frame[target], groups=frame[group_column])
        )
        return frame.iloc[train_idx], frame.iloc[test_idx], "spatial_group_holdout"

    warnings.warn(
        "Sem coluna temporal ou espacial: usando divisão estratificada aleatória. "
        "As métricas podem ser otimistas.",
        stacklevel=2,
    )
    train, test = train_test_split(
        frame, test_size=0.2, random_state=42, stratify=frame[target]
    )
    return train, test, "random_stratified_holdout"


def build_pipeline(X: pd.DataFrame, estimator) -> Pipeline:
    numeric = X.select_dtypes(include=["number", "bool"]).columns.tolist()
    categorical = [column for column in X.columns if column not in numeric]

    transformers = []
    if numeric:
        numeric_pipeline = Pipeline(
            [("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
        )
        transformers.append(("numeric", numeric_pipeline, numeric))
    if categorical:
        categorical_pipeline = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        transformers.append(("categorical", categorical_pipeline, categorical))

    return Pipeline(
        [("preprocessor", ColumnTransformer(transformers)), ("classifier", estimator)]
    )


def evaluate(y_true, probabilities, predictions) -> dict:
    metrics = {
        "accuracy": accuracy_score(y_true, predictions),
        "precision": precision_score(y_true, predictions, zero_division=0),
        "recall": recall_score(y_true, predictions, zero_division=0),
        "f1": f1_score(y_true, predictions, zero_division=0),
        "average_precision": average_precision_score(y_true, probabilities),
    }
    metrics["roc_auc"] = (
        roc_auc_score(y_true, probabilities) if len(np.unique(y_true)) == 2 else None
    )
    return {key: round(float(value), 4) if value is not None else None for key, value in metrics.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Treina modelos de expansão urbana.")
    parser.add_argument("--data", required=True, help="CSV com uma linha por célula.")
    parser.add_argument("--target", default="urbanized_within_5y")
    parser.add_argument(
        "--group-column",
        default="spatial_group",
        help="Coluna que identifica blocos/regiões para holdout espacial. Use '' para desativar.",
    )
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument(
        "--time-column",
        default="observation_year",
        help="Coluna do ano inicial da janela histórica; use string vazia para desativar.",
    )
    args = parser.parse_args()

    data_path = Path(args.data)
    frame = pd.read_csv(data_path)
    if args.target not in frame:
        raise ValueError(f"Alvo '{args.target}' não encontrado no CSV.")
    frame = frame.dropna(subset=[args.target]).copy()
    labels = set(frame[args.target].unique().tolist())
    if not labels.issubset({0, 1, False, True}) or len(labels) < 2:
        raise ValueError("O alvo precisa conter as duas classes binárias: 0 e 1.")

    group_column = args.group_column or None
    time_column = args.time_column or None
    train_frame, test_frame, validation_strategy = split_data(
        frame, args.target, group_column, time_column
    )

    excluded = DEFAULT_EXCLUDED | {args.target}
    if time_column:
        excluded.add(time_column)
    if group_column:
        excluded.add(group_column)
    feature_columns = [column for column in frame.columns if column not in excluded]
    if not feature_columns:
        raise ValueError("Nenhuma variável preditora foi encontrada.")

    X_train = train_frame[feature_columns]
    y_train = train_frame[args.target].astype(int)
    X_test = test_frame[feature_columns]
    y_test = test_frame[args.target].astype(int)

    estimators = {
        "random_forest": RandomForestClassifier(
            n_estimators=400,
            max_depth=None,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "xgboost": XGBClassifier(
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        ),
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, estimator in estimators.items():
        pipeline = build_pipeline(X_train, estimator)
        pipeline.fit(X_train, y_train)
        probabilities = pipeline.predict_proba(X_test)[:, 1]
        predictions = (probabilities >= args.threshold).astype(int)
        metrics = evaluate(y_test, probabilities, predictions)
        joblib.dump(pipeline, ARTIFACTS / f"{name}.joblib")
        results[name] = metrics
        print(f"\n{name}: {json.dumps(metrics, ensure_ascii=False)}")

    metadata = {
        "trained": True,
        "target": args.target,
        "prediction_horizon_years": 5,
        "validation_strategy": validation_strategy,
        "training_periods": sorted(train_frame[time_column].dropna().unique().tolist()) if time_column and time_column in train_frame else [],
        "testing_periods": sorted(test_frame[time_column].dropna().unique().tolist()) if time_column and time_column in test_frame else [],
        "threshold": args.threshold,
        "feature_columns": feature_columns,
        "training_rows": len(train_frame),
        "testing_rows": len(test_frame),
        "models": results,
        "message": "Modelos treinados. Métricas dependem da qualidade e representatividade dos dados.",
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"\nMetadados salvos em: {METADATA_PATH}")


if __name__ == "__main__":
    main()
