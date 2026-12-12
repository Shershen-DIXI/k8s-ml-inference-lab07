import os
import sys

from mlflow import MlflowClient

client = MlflowClient(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
version = sys.argv[1]
client.set_registered_model_alias("titanic-survival", "champion", version)
print(f"champion -> version {version}")