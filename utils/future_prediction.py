import sys

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from utils.prediction_model import (
    DATA,
    FEATURES,
    NUMERIC,
    CATEGORICAL,
    make_features,
    create_model
)


# ==========================================
# 保存先の設定
# ==========================================

MODEL_PATH = DATA / "future_model.joblib"

NO_ODDS_MODEL_PATH = (
    DATA / "future_no_odds_model.joblib"
)


# ==========================================
# オッズなしの特徴量
# ==========================================

NO_ODDS_FEATURES = [

    col for col in FEATURES

    if col not in [
        "人気",
        "単勝オッズ"
    ]
]


# ==========================================
# 過去データ読み込み
# ==========================================

def read_history():

    return pd.read_csv(

        DATA / "2023_2025_all_races.csv",

        dtype={"race_id": str},

        low_memory=False
    )


# ==========================================
# オッズなしモデル
# ==========================================

def create_no_odds_model():

    numeric = [
        col for col in NUMERIC
        if col in NO_ODDS_FEATURES
    ]

    preprocess = ColumnTransformer([

        (
            "num",

            SimpleImputer(
                strategy="median",
                add_indicator=True
            ),

            numeric
        ),

        (
            "cat",

            OneHotEncoder(
                handle_unknown="ignore"
            ),

            CATEGORICAL
        )

    ])

    return Pipeline([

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


# ==========================================
# 将来レース用モデルの学習
# ==========================================

def train_future_model(no_odds=False):

    print("過去データ読み込み中")

    df = read_history()

    print("特徴量作成中")

    df = make_features(df)

    complete = (
        df.groupby("race_id")["勝利"]
        .transform("sum") > 0
    )

    train = df[
        df["日付"].dt.year.isin(
            [2023, 2024, 2025]
        ) & complete
    ].copy()

    features = (
        NO_ODDS_FEATURES
        if no_odds
        else FEATURES
    )

    accuracy = None
    count = None

    # ======================================
    # オッズなしモデルの精度検証
    # ======================================

    if no_odds:

        print("オッズなしモデルの精度検証開始")

        validation_train = train[
            train["日付"].dt.year < 2025
        ]

        validation_test = train[
            train["日付"].dt.year == 2025
        ].copy()

        validation_model = create_no_odds_model()

        validation_model.fit(

            validation_train[features],

            validation_train["勝利"]
        )

        validation_test["score"] = (
            validation_model.predict_proba(
                validation_test[features]
            )[:, 1]
        )

        top = (

            validation_test.sort_values(

                [
                    "race_id",
                    "score",
                    "馬番",
                    "馬名"
                ],

                ascending=[
                    True,
                    False,
                    True,
                    True
                ]

            ).drop_duplicates("race_id")
        )

        accuracy = float(
            top["勝利"].mean() * 100
        )

        count = len(top)

        print()
        print("==============================")

        print(
            "評価レース数:",
            count
        )

        print(
            f"オッズなしモデル 2025年的中率: "
            f"{accuracy:.2f}%"
        )

        print("==============================")
        print()

    # ======================================
    # 3年間のデータで学習
    # ======================================

    model = (

        create_no_odds_model()

        if no_odds

        else create_model()
    )

    print("将来レース用モデル学習開始")

    print("学習データ数:", len(train))

    model.fit(

        train[features],

        train["勝利"]
    )

    print("学習完了")

    bundle = {

        "model": model,

        "last_date": (
            train["日付"].max()
            .strftime("%Y-%m-%d")
        ),

        "features": features,

        "accuracy_2025": accuracy,

        "evaluation_races": count
    }

    path = (

        NO_ODDS_MODEL_PATH

        if no_odds

        else MODEL_PATH
    )

    joblib.dump(

        bundle,

        path,

        compress=3
    )

    print("保存完了:", path)

    return bundle


# ==========================================
# 将来レース予測
# ==========================================

def predict_future(
    entries,
    race,
    history,
    bundle
):

    features_used = list(
        bundle["features"]
    )

    if features_used not in (
        FEATURES,
        NO_ODDS_FEATURES
    ):

        raise ValueError(
            "モデルを再学習してください。"
        )

    uses_odds = (
        "単勝オッズ" in features_used
    )

    date = pd.Timestamp(
        race["開催日"]
    ).normalize()

    if date <= pd.Timestamp(bundle["last_date"]):

        raise ValueError(
            "学習期間より後の開催日を選択してください。"
        )

    entries = entries.copy()

    # ======================================
    # 入力データ確認
    # ======================================

    for col in ["馬名", "騎手"]:

        entries[col] = (
            entries[col]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    if not 2 <= len(entries) <= 18:

        raise ValueError(
            "出走馬は2～18頭にしてください。"
            "出走馬が確定していない可能性があります。"
        )

    if (

        entries["馬名"].eq("").any()

        or entries["騎手"].eq("").any()

    ):

        raise ValueError(
            "馬名または騎手が未確定です。"
        )

    if entries["馬名"].duplicated().any():

        raise ValueError(
            "同じ馬が複数入力されています。"
        )

    # ======================================
    # 数値データ確認
    # ======================================

    cols = (

        ["斤量", "単勝オッズ"]

        if uses_odds

        else ["斤量"]
    )

    for col in cols:

        entries[col] = pd.to_numeric(
            entries[col],
            errors="coerce"
        )

        if (

            entries[col].isna().any()

            or not np.isfinite(entries[col]).all()

            or (entries[col] <= 0).any()

        ):

            raise ValueError(
                f"{col}を正しく入力してください。"
            )

    if (

        uses_odds

        and (entries["単勝オッズ"] < 1).any()

    ):

        raise ValueError(
            "単勝オッズは1以上にしてください。"
        )

    # 馬番確認
    entries["馬番"] = pd.to_numeric(

        entries["馬番"],

        errors="coerce"
    )

    if (

        entries["馬番"].isna().any()

        or not entries["馬番"].between(1, 18).all()

        or not entries["馬番"].mod(1).eq(0).all()

        or entries["馬番"].duplicated().any()

    ):

        raise ValueError(
            "馬番が未確定、または不正な値です。"
        )

    # ======================================
    # オッズ有無による切り替え
    # ======================================

    if uses_odds:

        entries["人気"] = (
            entries["単勝オッズ"]
            .rank(method="min")
        )

    else:

        # オッズと人気を使用しない
        entries["単勝オッズ"] = np.nan

        entries["人気"] = np.nan

    # ======================================
    # レース条件を設定
    # ======================================

    entries["race_id"] = "manual_future"

    entries["日付"] = date

    entries["競馬場"] = race["競馬場"]

    entries["芝ダート"] = race["コース"]

    entries["距離"] = race["距離(m)"]

    entries["馬場状態"] = race["馬場状態"]

    entries["着順"] = None

    # ======================================
    # 過去成績と結合
    # ======================================

    past = history.copy()

    past["日付"] = pd.to_datetime(

        past["日付"],

        errors="coerce"
    )

    past = past[
        past["日付"] < date
    ]

    combined = pd.concat(

        [past, entries],

        ignore_index=True,

        sort=False
    )

    features = make_features(combined)

    result = features[
        features["race_id"] == "manual_future"
    ].copy()

    # ======================================
    # 勝率予測
    # ======================================

    result["RFスコア"] = (

        bundle["model"].predict_proba(
            result[features_used]
        )[:, 1]
    )

    total = result["RFスコア"].sum()

    if total > 0:

        result["予測勝率(%)"] = (

            result["RFスコア"]

            / total * 100
        )

    else:

        result["予測勝率(%)"] = (

            100 / len(result)
        )

    # 予測順位
    result = result.sort_values(

        [
            "予測勝率(%)",
            "馬番"
        ],

        ascending=[
            False,
            True
        ]

    ).reset_index(drop=True)

    result["予測順位"] = result.index + 1

    return result


# ==========================================
# 学習実行
# ==========================================

if __name__ == "__main__":

    train_future_model(

        no_odds="--no-odds" in sys.argv
    )