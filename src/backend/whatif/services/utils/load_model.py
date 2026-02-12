from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from functools import lru_cache
from typing import Any

from django.conf import settings

import numpy as np
import pandas as pd

import joblib

import xgboost as xgb
import lightgbm as lgb

@dataclass(frozen=True)
class LoadedModel:
    model_type: str
    model: Any

@lru_cache(maxsize=16)
def load_whatif_model(model_type: str) -> LoadedModel:
    MODEL_TYPE = model_type.lower()
    model_dir = Path(settings.BASE_DIR) / 'whatif' / 'whatif_models'

    # 1) XGBoost: json
    if MODEL_TYPE == "xgboost":
        path = os.path.join(model_dir, 'xgboost.json')
        loaded_xgb_model = xgb.XGBRegressor()
        loaded_xgb_model.load_model(str(path)) 
        return LoadedModel(model_type="xgboost", model=loaded_xgb_model)

    # 2) LightGBM: 보통 txt
    if MODEL_TYPE == "lightgbm":
        path = os.path.join(model_dir, 'lightgbm.txt')
        loaded_lgbm_model = lgb.Booster(model_file=str(path))
        return LoadedModel(model_type="lightgbm", model=loaded_lgbm_model)

    # 3) sklearn RandomForest / GBM: joblib/pkl 권장
    if MODEL_TYPE in ("random_forest", "gradient_boosting"):
        path = os.path.join(model_dir, f"{MODEL_TYPE}.pkl")
        loaded_sk_model = joblib.load(path)
        return LoadedModel(model_type=MODEL_TYPE, model=loaded_sk_model)

    raise ValueError(f"Unsupported model_type: {model_type}")