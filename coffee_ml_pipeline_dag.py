import typing

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator
import pandas as pd
import mlflow
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

from sklearn.model_selection import train_test_split

import datetime as dt

from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate


MLFLOW_URI: typing.Final = "http://localhost:5001"


def load_data():
    ds: typing.Final = pd.read_csv("coffee.csv")
    ds.to_parquet("raw.parquet")


def feature_engineering():
    ds: typing.Final = pd.read_parquet("raw.parquet")
    ds["Date"] = pd.to_datetime(ds["Date"])
    ds["day_of_month"] = ds["Date"].dt.day
    ds["week_of_year"] = ds["Date"].dt.isocalendar().week.astype(int)
    ds["is_weekend"] = (ds["Date"].dt.weekday >= 5).astype(int)
    ds.to_parquet("features.parquet")


def train_and_log():
    ds: typing.Final = pd.read_parquet("features.parquet")

    X: typing.Final = ds.drop(
        columns=[
            "coffee_name",  # target
            "Date",  # берем только производные этого признака
            "Time",  # берем только производные этого признака
            "cash_type",  # только одно значение
            "Weekdaysort",  # лучше оставить в виде категорий, чтобы модель не думала, что вторник меньше пятницы
            "Monthsort",  # тоже лучше оставить в виде категорий
        ]
    )
    y: typing.Final = ds["coffee_name"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    num_features: typing.Final = [
        "hour_of_day",
        "day_of_month",
        "week_of_year",
        "is_weekend",
    ]
    cat_features: typing.Final = ["Time_of_Day", "Weekday", "Month_name"]

    preprocessor: typing.Final = ColumnTransformer(
        [
            ("numeric", Pipeline([("scaler", StandardScaler())]), num_features),
            (
                "categorical",
                Pipeline([("onehot", OneHotEncoder(handle_unknown="ignore"))]),
                cat_features,
            ),
        ]
    )
    optuna_best_params: typing.Final = {
        "n_estimators": 83,
        "max_depth": 17,
        "min_samples_split": 3,
        "min_samples_leaf": 1,
    }

    model: typing.Final = RandomForestClassifier(
        **optuna_best_params, random_state=42, n_jobs=-1
    )
    model_name: typing.Final = model.__class__.__name__

    trained_model: typing.Final = Pipeline([("prep", preprocessor), ("model", model)])
    trained_model.fit(X_train, y_train)

    y_pred: typing.Final = trained_model.predict(X_test)
    scores: typing.Final = cross_validate(
        trained_model,
        X_train,
        y_train,
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
        scoring=["accuracy", "f1_macro"],
    )
    metrics: typing.Final = {
        "test_accuracy": accuracy_score(y_test, y_pred),
        "test_f1_macro": f1_score(y_test, y_pred, average="macro"),
        "cv_accuracy": scores["test_accuracy"].mean(),
        "cv_f1_macro": scores["test_f1_macro"].mean(),
    }

    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment("coffee_sales_classification")
    with mlflow.start_run(run_name=f"{model_name}_{dt.datetime.now().timestamp()}"):
        mlflow.log_param("model", model_name)
        for one_param_name, one_param_value in model.get_params().items():
            mlflow.log_param(one_param_name, one_param_value)

        for one_metric_name, one_metric_value in metrics.items():
            mlflow.log_metric(one_metric_name, one_metric_value)

        mlflow.sklearn.log_model(trained_model, name=model_name)


with DAG(
    dag_id="coffee_ml_pipeline",
    start_date=dt.datetime(2026, 1, 1),
    schedule="@weekly",
    catchup=False,
) as dag:
    task_load = PythonOperator(
        task_id="load_data",
        python_callable=load_data,
    )

    task_features = PythonOperator(
        task_id="feature_engineering",
        python_callable=feature_engineering,
    )

    task_train = PythonOperator(
        task_id="train_and_log",
        python_callable=train_and_log,
    )

    task_load >> task_features >> task_train
