from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# ==========================================
# ファイル設定
# ==========================================

BASE = Path(__file__).resolve().parents[1]

DATA = BASE / "data"


# ==========================================
# 予測に使用する特徴量
# ==========================================

NUMERIC = [
    "人気",
    "単勝オッズ",
    "距離",
    "馬番",
    "斤量",
    "出走頭数",
    "馬過去出走数",
    "馬過去勝率",
    "馬過去3着以内率",
    "馬過去平均着順",
    "騎手過去出走数",
    "騎手過去勝率",
    "騎手過去3着以内率",
    "同芝ダート過去出走数",
    "同芝ダート過去勝率"
]

CATEGORICAL = [
    "競馬場",
    "芝ダート",
    "馬場状態"
]

FEATURES = NUMERIC + CATEGORICAL


# ==========================================
# 過去成績の特徴量作成
# ==========================================

def add_history(df, keys, prefix):

    day = df.groupby(
        keys + ["日付"],
        dropna=False
    ).agg(

        n=("勝利", "size"),
        wins=("勝利", "sum"),
        top3=("3着以内", "sum"),
        rank_sum=("着順数値", "sum"),
        rank_n=("着順数値", "count")

    ).reset_index().sort_values("日付")

    cols = [
        "n",
        "wins",
        "top3",
        "rank_sum",
        "rank_n"
    ]

    # 当日の結果を除いた過去成績
    previous = (
        day.groupby(keys, dropna=False)[cols].cumsum()
        - day[cols]
    )

    runs = previous["n"]

    day[prefix + "過去出走数"] = runs

    day[prefix + "過去勝率"] = (
        previous["wins"] / runs.replace(0, np.nan)
    )

    day[prefix + "過去3着以内率"] = (
        previous["top3"] / runs.replace(0, np.nan)
    )

    day[prefix + "過去平均着順"] = (
        previous["rank_sum"]
        / previous["rank_n"].replace(0, np.nan)
    )

    names = [
        prefix + "過去出走数",
        prefix + "過去勝率",
        prefix + "過去3着以内率",
        prefix + "過去平均着順"
    ]

    return df.merge(
        day[keys + ["日付"] + names],

        on=keys + ["日付"],

        how="left",

        validate="many_to_one"
    )


# ==========================================
# データの前処理
# ==========================================

def make_features(df):

    df = df.copy()

    df["日付"] = pd.to_datetime(
        df["日付"],
        errors="coerce"
    ).dt.normalize()

    df = df.dropna(
        subset=["日付", "race_id", "馬名"]
    )

    # 出走取消・競走除外を除く
    df = df[
        ~df["着順"].astype(str).str.contains(
            "取消|除外",
            na=False
        )
    ].copy()

    df = df.drop_duplicates(
        ["race_id", "馬名"]
    )

    # 着順を数値に変換
    df["着順数値"] = pd.to_numeric(
        df["着順"],
        errors="coerce"
    )

    df.loc[
        df["着順数値"] <= 0,
        "着順数値"
    ] = np.nan

    df["勝利"] = (
        df["着順数値"] == 1
    ).astype(int)

    df["3着以内"] = (
        df["着順数値"].between(1, 3)
    ).astype(int)

    # 数値データの整形
    for col in [
        "人気",
        "単勝オッズ",
        "距離",
        "馬番",
        "斤量"
    ]:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

        df.loc[df[col] <= 0, col] = np.nan

    # 文字データの欠損処理
    for col in CATEGORICAL + ["騎手"]:

        df[col] = (
            df[col]
            .fillna("不明")
            .astype(str)
        )

    # レースごとの出走頭数
    df["出走頭数"] = (
        df.groupby("race_id")["馬名"]
        .transform("size")
    )

    print("馬の過去成績を作成中")

    df = add_history(
        df,
        ["馬名"],
        "馬"
    )

    print("騎手の過去成績を作成中")

    df = add_history(
        df,
        ["騎手"],
        "騎手"
    )

    print("芝ダート別成績を作成中")

    df = add_history(
        df,
        ["馬名", "芝ダート"],
        "同芝ダート"
    )

    return df


# ==========================================
# Random Forestモデル
# ==========================================

def create_model():

    preprocess = ColumnTransformer([

        (
            "num",
            SimpleImputer(
                strategy="median",
                add_indicator=True
            ),
            NUMERIC
        ),

        (
            "cat",
            OneHotEncoder(
                handle_unknown="ignore"
            ),
            CATEGORICAL
        )

    ])

    model = Pipeline([

        ("prep", preprocess),

        (
            "rf",
            RandomForestClassifier(

                n_estimators=200,

                max_depth=12,

                min_samples_leaf=10,

                random_state=42,

                n_jobs=-1
            )
        )

    ])

    return model


# ==========================================
# 学習・予測
# ==========================================

def main():

    print("データ読み込み中")

    df = pd.read_csv(

        DATA / "2023_2025_all_races.csv",

        dtype={"race_id": str},

        low_memory=False
    )

    print("特徴量作成中")

    df = make_features(df)

    year = df["日付"].dt.year

    # 勝利馬が確認できるレースのみ使用
    complete = (
        df.groupby("race_id")["勝利"]
        .transform("sum") > 0
    )

    # 2023年・2024年で学習
    train = df[
        year.isin([2023, 2024]) & complete
    ].copy()

    # 2025年で予測
    test = df[
        (year == 2025) & complete
    ].copy()

    print("学習データ:", len(train))
    print("予測データ:", len(test))

    model = create_model()

    print("Random Forest 学習開始")

    model.fit(
        train[FEATURES],
        train["勝利"]
    )

    print("学習完了")

    # 勝利クラスの予測確率
    test["RFスコア"] = model.predict_proba(
        test[FEATURES]
    )[:, 1]

    # レース内で予測勝率の合計を100%に換算
    total = (
        test.groupby("race_id")["RFスコア"]
        .transform("sum")
    )

    test["予測勝率(%)"] = np.where(

        total > 0,

        test["RFスコア"]
        / total.replace(0, np.nan) * 100,

        100 / test["出走頭数"]
    )

    # レースごとの予測順位
    test = test.sort_values(

        [
            "race_id",
            "予測勝率(%)",
            "馬番",
            "馬名"
        ],

        ascending=[
            True,
            False,
            True,
            True
        ]
    )

    test["予測順位"] = (
        test.groupby("race_id").cumcount() + 1
    )

    # ======================================
    # 予測精度の確認
    # ======================================

    top = test[
        test["予測順位"] == 1
    ]

    favorite = (
        test.dropna(subset=["人気"])
        .sort_values(
            ["race_id", "人気", "馬番", "馬名"]
        )
        .drop_duplicates("race_id")
    )

    # 両方の方法で比較可能なレース
    matched = top[
        ["race_id", "勝利"]
    ].merge(

        favorite[["race_id", "勝利"]],

        on="race_id",

        suffixes=("_RF", "_人気")
    )

    print()
    print("==============================")
    print("2025年の予測結果")
    print("==============================")

    print("レース数:", len(top))
    print("比較対象:", len(matched))

    print(
        f"Random Forest 的中率: "
        f"{matched['勝利_RF'].mean() * 100:.2f}%"
    )

    print(
        f"1番人気 的中率: "
        f"{matched['勝利_人気'].mean() * 100:.2f}%"
    )

    # ======================================
    # CSV保存
    # ======================================

    cols = [

        "race_id",
        "日付",
        "競馬場",
        "レース番号",
        "馬番",
        "馬名",
        "騎手",
        "芝ダート",
        "距離",
        "馬場状態",
        "人気",
        "単勝オッズ",
        "出走頭数",
        "馬過去出走数",
        "馬過去勝率",
        "馬過去3着以内率",
        "馬過去平均着順",
        "予測順位",
        "予測勝率(%)",
        "着順",
        "着順数値",
        "勝利"
    ]

    test[cols].to_csv(

        DATA / "predictions_2025.csv",

        index=False,

        encoding="utf-8-sig"
    )

    print()
    print("保存完了")
    print("data/predictions_2025.csv")


if __name__ == "__main__":

    main()