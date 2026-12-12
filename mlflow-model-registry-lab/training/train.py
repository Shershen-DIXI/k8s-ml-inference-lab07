"""Обучение модели (вариант A: выживет ли пассажир Титаника) с логированием в MLflow."""
import argparse
import os
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).parent
FEATURES = ["Pclass", "Sex", "Age", "SibSp", "Parch", "Fare"]
MODEL_NAME = "titanic-survival"

parser = argparse.ArgumentParser()
parser.add_argument("--model", choices=["logreg", "rf"], default="logreg")
args = parser.parse_args()

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
mlflow.set_experiment("titanic-survival")

df = pd.read_csv(ROOT / "data" / "titanic_train.csv")
X_train, X_test, y_train, y_test = train_test_split(
    df[FEATURES], df["Survived"], test_size=0.2, random_state=42, stratify=df["Survived"]
)

if args.model == "logreg":
    params = {"C": 1.0, "max_iter": 1000}
    estimator = LogisticRegression(**params)
else:
    params = {"n_estimators": 200, "max_depth": 6, "random_state": 42}
    estimator = RandomForestClassifier(**params)

# Предобработка внутри модели: медиана для Age, кодирование Sex
preprocess = ColumnTransformer(
    [
        ("age", SimpleImputer(strategy="median"), ["Age"]),
        ("sex", OneHotEncoder(drop="if_binary"), ["Sex"]),
    ],
    remainder="passthrough",
)
model = Pipeline([("prep", preprocess), ("clf", estimator)])

with mlflow.start_run(run_name=args.model):
    mlflow.log_params(
        {"model_type": args.model, "features": ",".join(FEATURES), "test_size": 0.2, **params}
    )

    model.fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "accuracy": accuracy_score(y_test, pred),
        "f1": f1_score(y_test, pred),
        "roc_auc": roc_auc_score(y_test, proba),
    }
    mlflow.log_metrics(metrics)

    signature = infer_signature(X_train, model.predict(X_train))
    mlflow.sklearn.log_model(
        sk_model=model,
        artifact_path="model",
        signature=signature,
        input_example=X_train.head(3),
        registered_model_name=MODEL_NAME,
    )
    print(f"model: {args.model}, metrics: { {k: round(v, 3) for k, v in metrics.items()} }")