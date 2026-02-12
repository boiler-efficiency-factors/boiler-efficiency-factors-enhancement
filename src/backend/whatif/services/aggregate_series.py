import numpy as np
import pandas as pd
from .validate import validate_changes

def aggregate_series(ts: pd.Series, baseline: np.ndarray, changed: np.ndarray, bucket: str):
    df = pd.DataFrame({"ts": ts, "baseline": baseline, "changed": changed})
    df["delta"] = df["changed"] - df["baseline"]
    df["pct"] = np.where(df["baseline"] != 0, (df["delta"] / df["baseline"]) * 100.0, np.nan)

    if bucket == "raw":
        g = df
        key = df["ts"]
    else:
        rule = {"1h": "h", "1d": "D"}[bucket]
        # timezone 정보를 유지하면서 period로 변환
        tz = df["ts"].dt.tz
        df["bucket_ts"] = df["ts"].dt.tz_localize(None).dt.to_period(rule).dt.start_time
        if tz is not None:
            df["bucket_ts"] = df["bucket_ts"].dt.tz_localize(tz)
        g = df.groupby("bucket_ts", as_index=False).mean(numeric_only=True)
        key = g["bucket_ts"]

    series = []
    for i in range(len(g)):
        series.append({
            "ts": key.iloc[i].isoformat(),
            "baseline_mean": float(g["baseline"].iloc[i]),
            "changed_mean": float(g["changed"].iloc[i]),
            "mean_delta": float(g["delta"].iloc[i]),
            "percent_change": float(g["pct"].iloc[i]),
        })
    return series