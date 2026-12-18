from utils.upcoming_analysis import show_past_performance

import streamlit as st
import pandas as pd

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

WEEKDAYS = ["月", "火", "水", "木", "金", "土", "日"]


# ==========================================
# 勝率予測画面への移動
# ==========================================

def move_to_prediction(race_name, venue, race_date):

    st.session_state.page = "勝率予測"

    st.session_state.prediction_mode = "将来レース予測"

    st.session_state.prediction_requested_race = {

        "レース名": race_name,

        "競馬場": venue,

        "開催日": race_date

    }


# ==========================================
# 開催予定レース画面
# ==========================================

def show_upcoming_races():

    st.title("🏇 開催予定レース")

    st.caption(
        "JRA重賞レースの開催情報をチェックしよう"
    )

    # 年度別CSVを自動取得
    csv_files = sorted(
        DATA_DIR.glob("jra_*_upcoming_grades.csv")
    )

    if not csv_files:

        st.error("開催予定レースのCSVが見つかりません。")
        return

    # CSVを結合
    df = pd.concat(
        [
            pd.read_csv(file, encoding="utf-8-sig")
            for file in csv_files
        ],
        ignore_index=True
    )

    df["開催日"] = pd.to_datetime(
        df["開催日"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["開催日"]
    )

    # 終了したレースを除外
    today = datetime.now(
        ZoneInfo("Asia/Tokyo")
    ).date()

    df = df[
        df["開催日"].dt.date >= today
    ].copy()

    df = df.drop_duplicates(
        subset=["開催日", "レース名", "競馬場"]
    )

    df = df.sort_values(
        ["開催日", "競馬場"]
    ).reset_index(drop=True)

    df["開催年"] = df["開催日"].dt.year

    df["開催月"] = df["開催日"].dt.month

    # 曜日を取得
    df["曜日"] = df["開催日"].dt.weekday.map(
        dict(enumerate(WEEKDAYS))
    )

    # 格付け申請中のL競走に対応
    mask = df["レース名"].str.startswith(
        "L ",
        na=False
    )

    df.loc[mask, "グレード"] = "L"

    df.loc[mask, "レース名"] = (
        df.loc[mask, "レース名"].str[2:]
    )

    if df.empty:

        st.info(
            "現在、開催予定のレースはありません。"
        )

        return

    # ======================================
    # レース件数
    # ======================================

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "開催予定レース",
        len(df)
    )

    col2.metric(
        "2026年",
        len(df[df["開催年"] == 2026])
    )

    col3.metric(
        "2027年",
        len(df[df["開催年"] == 2027])
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "G1",
        len(df[df["グレード"] == "G1"])
    )

    col2.metric(
        "G2",
        len(df[df["グレード"] == "G2"])
    )

    col3.metric(
        "G3",
        len(df[df["グレード"] == "G3"])
    )

    col4.metric(
        "障害重賞",
        len(
            df[
                df["グレード"].str.startswith(
                    "J・",
                    na=False
                )
            ]
        )
    )

    st.divider()

    # ======================================
    # 絞り込み機能
    # ======================================

    st.subheader("レースを探す")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        year = st.selectbox(
            "開催年",
            ["すべて"] + sorted(
                df["開催年"].unique().tolist()
            )
        )

    with col2:

        month = st.selectbox(
            "開催月",
            ["すべて"] + list(range(1, 13))
        )

    with col3:

        grade = st.selectbox(
            "グレード",
            [
                "すべて",
                "G1",
                "G2",
                "G3",
                "J・G1",
                "J・G2",
                "J・G3",
                "L",
                "未確定"
            ]
        )

    with col4:

        venue = st.selectbox(
            "競馬場",
            ["すべて"] + sorted(
                df["競馬場"].unique().tolist()
            )
        )

    race_keyword = st.text_input(
        "レース名検索",
        placeholder="例：有馬記念"
    )

    filtered = df.copy()

    if year != "すべて":

        filtered = filtered[
            filtered["開催年"] == year
        ]

    if month != "すべて":

        filtered = filtered[
            filtered["開催月"] == month
        ]

    if grade != "すべて":

        filtered = filtered[
            filtered["グレード"] == grade
        ]

    if venue != "すべて":

        filtered = filtered[
            filtered["競馬場"] == venue
        ]

    if race_keyword:

        filtered = filtered[
            filtered["レース名"].str.contains(
                race_keyword,
                case=False,
                regex=False,
                na=False
            )
        ]

    st.divider()

    # ======================================
    # レース一覧
    # ======================================

    st.subheader("開催予定レース一覧")

    st.caption(
        f"{len(filtered)}件のレースが見つかりました"
    )

    colors = {

        "G1": "blue",
        "G2": "red",
        "G3": "green",
        "J・G1": "violet",
        "J・G2": "violet",
        "J・G3": "violet",
        "L": "orange",
        "未確定": "gray"

    }

    if filtered.empty:

        st.warning("該当するレースがありません。")
        return

    # 年度ごとに表示
    for race_year, year_df in filtered.groupby("開催年"):

        st.header(f"{race_year}年")

        for index, race in year_df.iterrows():

            race_id = (
                f"{race['開催日'].date()}_"
                f"{race['競馬場']}_"
                f"{race['レース名']}"
            )

            date_text = (
                race["開催日"].strftime("%Y年%m月%d日")
                + f"（{race['曜日']}）"
            )

            distance = (
                f"{int(race['距離(m)'])}m"
                if pd.notna(race["距離(m)"])
                else "距離未定"
            )

            with st.container(border=True):

                col1, col2, col3 = st.columns([2, 4, 2])

                with col1:

                    st.markdown(f"**{date_text}**")

                    color = colors.get(
                        race["グレード"],
                        "gray"
                    )

                    st.markdown(
                        f":{color}[**{race['グレード']}**]"
                    )

                with col2:

                    st.markdown(
                        f"### {race['レース名']}"
                    )

                    st.caption(
                        f"{race['競馬場']}競馬場 ｜ "
                        f"{race['コース']} ｜ "
                        f"{distance}"
                    )

                with col3:

                    is_open = (
                        st.session_state.get(
                            "selected_race"
                        ) == race_id
                    )

                    if st.button(
                        "閉じる" if is_open else "詳細を見る",
                        key=f"race_{race_id}",
                        use_container_width=True
                    ):

                        st.session_state["selected_race"] = (
                            None if is_open else race_id
                        )

                        st.rerun()

                    # 勝率予測への移動ボタン
                    if race_year == 2026:

                        st.button(
                            "勝率予測へ進む →",
                            key=f"predict_{race_id}",
                            on_click=move_to_prediction,
                            args=(
                                race["レース名"],
                                race["競馬場"],
                                race["開催日"].strftime(
                                    "%Y-%m-%d"
                                )
                            ),
                            use_container_width=True
                        )

                # ==================================
                # レース詳細
                # ==================================

                if (
                    st.session_state.get(
                        "selected_race"
                    ) == race_id
                ):

                    st.divider()

                    st.subheader("レース基本情報")

                    st.write("開催日：", date_text)

                    st.write(
                        "レース名：",
                        race["レース名"]
                    )

                    st.write(
                        "グレード：",
                        race["グレード"]
                    )

                    st.write(
                        "競馬場：",
                        race["競馬場"]
                    )

                    st.write("距離：", distance)

                    st.write(
                        "コース：",
                        race["コース"]
                    )

                    st.write(
                        "出走条件：",
                        race["出走条件"]
                    )

                    source = race.get("出典")

                    if pd.notna(source):

                        st.markdown(
                            f"[JRA公式開催情報]({source})"
                        )

                    if race_year != 2026:

                        st.caption(
                            "現在、勝率予測との連携は"
                            "2026年のレースに対応しています。"
                        )

                    st.divider()

                    # ==================================
                    # 出走馬情報
                    # ==================================

                    st.subheader("出走馬情報")

                    entries_path = (
                        DATA_DIR / "upcoming_entries.csv"
                    )

                    if entries_path.exists():

                        entries = pd.read_csv(
                            entries_path,
                            encoding="utf-8-sig"
                        )

                        race_entries = entries[

                            (
                                entries["開催日"]
                                ==
                                race["開催日"].strftime(
                                    "%Y-%m-%d"
                                )
                            )

                            &

                            (
                                entries["レース名"]
                                ==
                                race["レース名"]
                            )

                            &

                            (
                                entries["競馬場"]
                                ==
                                race["競馬場"]
                            )

                        ].copy()

                        if race_entries.empty:

                            st.info(
                                "出走馬情報はまだ取得されていません。"
                            )

                        else:

                            st.success(
                                f"{len(race_entries)}頭の"
                                "出走馬情報を取得済み"
                            )

                            race_entries = (
                                race_entries.sort_values("馬番")
                            )

                            st.dataframe(
                                race_entries[
                                    [
                                        "枠番",
                                        "馬番",
                                        "馬名",
                                        "性齢",
                                        "斤量",
                                        "騎手",
                                        "出走ステータス"
                                    ]
                                ],
                                hide_index=True,
                                use_container_width=True
                            )

                            st.caption(
                                f"情報取得日時："
                                f"{race_entries['情報取得日時'].max()}"
                            )

                            st.markdown(
                                f"[JRA公式出馬表]"
                                f"({race_entries.iloc[0]['出典URL']})"
                            )

                            # 他のメンバーの過去成績分析
                            show_past_performance(
                                race_entries,
                                race
                            )

                    else:

                        st.info(
                            "出走馬データがまだありません。"
                        )