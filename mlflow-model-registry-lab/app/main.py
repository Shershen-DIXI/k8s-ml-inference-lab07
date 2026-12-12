import os
from typing import Literal, Optional

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from fastapi import FastAPI
from mlflow import MlflowClient
from pydantic import BaseModel, Field

MODEL_NAME = os.getenv("MODEL_NAME", "titanic-survival")
MODEL_ALIAS = os.getenv("MODEL_ALIAS", "champion")
VARIANT = "titanic"

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))

# Модель загружается из Registry по алиасу
MODEL_URI = f"models:/{MODEL_NAME}@{MODEL_ALIAS}"
model = mlflow.sklearn.load_model(MODEL_URI)
MODEL_VERSION = MlflowClient().get_model_version_by_alias(MODEL_NAME, MODEL_ALIAS).version

app = FastAPI(title="Titanic Inference API", version=MODEL_VERSION)


class Passenger(BaseModel):
    Pclass: Literal[1, 2, 3]
    Sex: Literal["male", "female"]
    Age: Optional[float] = Field(default=None, ge=0, le=120)
    SibSp: int = Field(ge=0)
    Parch: int = Field(ge=0)
    Fare: float = Field(ge=0)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict")
def predict(p: Passenger) -> dict:
    X = pd.DataFrame(
        [
            {
                "Pclass": p.Pclass,
                "Sex": p.Sex,
                "Age": np.nan if p.Age is None else p.Age,
                "SibSp": p.SibSp,
                "Parch": p.Parch,
                "Fare": p.Fare,
            }
        ]
    )
    probability = float(model.predict_proba(X)[0, 1])
    return {
        "model_version": MODEL_VERSION,
        "model_alias": MODEL_ALIAS,
        "variant": VARIANT,
        "survival_probability": round(probability, 2),
        "survived": probability >= 0.5,
    }