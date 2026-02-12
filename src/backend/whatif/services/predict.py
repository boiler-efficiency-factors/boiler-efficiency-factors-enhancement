import numpy as np
import pandas as pd

from .utils.load_model import load_whatif_model
from workspace.ml_pipelines.utils.preprocessor import preprocessor

def predict_with_model(whatif_model_id: str, df: pd.DataFrame) -> np.ndarray:
    """
    whatif_model_id를 model_type으로 쓴다고 가정(예: xgboost/lightgbm/random_forest/gbm)
    """

    loaded = load_whatif_model(whatif_model_id)
    mtype = loaded.model_type
    model = loaded.model

    df_copy = df.copy()
    df_copy = df_copy.rename(columns={"ts": "생성일"})
    df_processed  = preprocessor(df_copy)
    X = df_processed.drop(columns=["효율(순간)"], errors="ignore")

    # XGBoost Booster
    if mtype == "xgboost":
        pred = model.predict(X)
        return pred.astype(float)

    # LightGBM Booster
    if mtype == "lightgbm":
        pred = model.predict(X)
        return np.asarray(pred, dtype=float)

    # sklearn RandomForest / GBM
    if mtype in ("random_forest", "gradient_boosting"):
        pred = model.predict(X)
        return np.asarray(pred, dtype=float)

    raise ValueError(f"Unsupported model_type: {mtype}")
