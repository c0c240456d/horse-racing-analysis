
import pandas as pd
import streamlit as st
from pathlib import Path

# CSVファイルの保存場所
DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "2023_2025_all_races.csv"
)


@st.cache_data
def load_data():

    # CSVの読み込み
    df = pd.read_csv(DATA_PATH, dtype={"race_id": str})

    # 日付型への変換
    df["日付"] = pd.to_datetime(
        df["日付"], errors="coerce"
    )

    # 数値型への変換
    numeric_columns = [
        "着順数値",
        "枠",
        "馬番",
        "人気",
        "単勝オッズ",
        "斤量",
        "距離",
        "後3F",
        "勝利",
        "3着以内"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    # 日付順に並べる
    df = df.sort_values("日付")

    return df
