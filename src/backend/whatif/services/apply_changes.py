import numpy as np
import pandas as pd
from .utils.load_spec import spec_feature_map
from .validate import validate_changes

def apply_changes(df: pd.DataFrame, spec: dict, changes: list[dict]):
    warnings = []
    fmap = spec_feature_map(spec)

    clipped_total = 0
    total_rows = len(df)

    for ch in changes:
        feat = ch["feature"]
        op = ch["op"]
        val = ch["value"]

        if feat not in df.columns:
            continue

        if op == "set":
            df[feat] = val
        elif op == "delta":
            df[feat] = df[feat] + val
        elif op == "scale":
            df[feat] = df[feat] * val

        mn = fmap[feat].get("min")
        if mn is not None :
            before = df[feat].copy()
            df[feat] = df[feat].clip(lower=mn + 0.1)
            clipped = (before != df[feat]).sum()
            clipped_total += int(clipped)

            if clipped > 0 and total_rows > 0:
                warnings.append({
                    "code": "CLIPPED",
                    "message": f"{clipped_total}개의 {feat} 값이 범위를 벗어나 clip 처리됨"
                })

    return df, warnings


