
import pandas as pd
import streamlit as st
from pathlib import Path
import unicodedata

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

HISTORY_PATH = DATA_DIR / "2023_2025_all_races.csv"


def normalize_name(name):
    return unicodedata.normalize(
        "NFKC", str(name)
    ).replace(" ", "").strip()


@st.cache_data
def load_history():

    df = pd.read_csv(
        HISTORY_PATH,
        encoding="utf-8-sig",
        usecols=[
            "race_id",
            "馬名",
            "日付",
            "着順数値",
            "競馬場",
            "芝ダート",
            "距離"
        ]
    )

    df["日付"] = pd.to_datetime(
        df["日付"], errors="coerce"
    )

    df["着順数値"] = pd.to_numeric(
        df["着順数値"], errors="coerce"
    )

    df["馬名キー"] = df["馬名"].map(normalize_name)

    df = df.dropna(
        subset=["日付", "馬名", "race_id"]
    )

    df = df.drop_duplicates(
        subset=["race_id", "馬名キー"]
    )

    return df


def analyze_entries(race_entries, race):

    history = load_history()

    # 対象レースより前のデータだけを使用
    history = history[
        history["日付"] < pd.Timestamp(race["開催日"])
    ]

    result = []

    for _, entry in race_entries.iterrows():

        horse_name = entry["馬名"]

        horse_history = history[
            history["馬名キー"] == normalize_name(horse_name)
        ]

        # 数値着順があるレースを集計対象にする
        horse_history = horse_history[
            horse_history["着順数値"] > 0
        ]

        count = len(horse_history)

        wins = int(
            (horse_history["着順数値"] == 1).sum()
        )

        top3 = int(
            (horse_history["着順数値"] <= 3).sum()
        )

        result.append({
            "馬番": entry["馬番"],
            "馬名": horse_name,
            "騎手": entry["騎手"],
            "出走回数": count,
            "勝利回数": wins,
            "勝率(%)": round(wins / count * 100, 1)
                if count else None,
            "3着以内率(%)": round(top3 / count * 100, 1)
                if count else None,
            "平均着順": round(
                horse_history["着順数値"].mean(), 1
            ) if count else None
        })

    return pd.DataFrame(result)


def show_past_performance(race_entries, race):

    st.divider()

    st.subheader("📊 出走馬の過去成績分析")

    st.caption("集計対象：2023年〜2025年の過去レース")

    if not HISTORY_PATH.exists():

        st.warning("過去成績CSVが見つかりません。")
        return

    result = analyze_entries(race_entries, race)

    st.dataframe(
        result,
        hide_index=True,
        use_container_width=True
    )

    valid = result[result["出走回数"] > 0]

    if valid.empty:

        st.info("対象馬の過去成績がありません。")
        return

    tab1, tab2, tab3 = st.tabs([
        "勝率比較",
        "3着以内率比較",
        "平均着順比較"
    ])

    with tab1:

        st.bar_chart(
            valid.set_index("馬名")["勝率(%)"],
            horizontal=True
        )

    with tab2:

        st.bar_chart(
            valid.set_index("馬名")["3着以内率(%)"],
            horizontal=True
        )

    with tab3:

        st.bar_chart(
            valid.set_index("馬名")["平均着順"],
            horizontal=True
        )

        st.caption("平均着順は数値が小さいほど好成績です。")

    if (result["出走回数"] == 0).any():

        st.info(
            "出走回数0の馬は、対象期間内に"
            "集計可能な成績がありません。"
        )

    if (valid["出走回数"] < 5).any():

        st.warning(
            "出走回数が5回未満の馬は、"
            "成績の信頼性に注意してください。"
        )
