import pandas as pd
import logging
from workspace.ml_pipelines.utils.load import load  


def load_period_df(start_dt, end_dt) -> pd.DataFrame:
    start_date = start_dt.date().isoformat()
    end_date = end_dt.date().isoformat()

    df = load(start_date, end_date) 
    if df is None or df.empty:
        return pd.DataFrame()

    if "생성일" in df.columns:
        df = df.rename(columns={"생성일": "ts"})
    # CSV 형식: "2025-09-09 00:00:03" (24시간 형식)
    df["ts"] = pd.to_datetime(df["ts"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    df = df.dropna(subset=["ts"])

    # start_dt, end_dt가 timezone-aware면 df["ts"]도 UTC로 localize
    if start_dt.tzinfo is not None:
        df["ts"] = df["ts"].dt.tz_localize('UTC')
    else:
        # timezone-naive인 경우, start_dt, end_dt를 naive로 변환
        start_dt = start_dt.replace(tzinfo=None)
        end_dt = end_dt.replace(tzinfo=None)

    df = df[(df["ts"] >= start_dt) & (df["ts"] < end_dt)].copy()
    
    return df