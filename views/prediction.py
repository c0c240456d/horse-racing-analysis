import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import joblib

from datetime import datetime
from zoneinfo import ZoneInfo

from utils.future_prediction import (
    DATA,
    MODEL_PATH,
    NO_ODDS_MODEL_PATH,
    read_history,
    predict_future
)

from utils.entry_fetcher import (
    RACE_IDS,
    fetch_entries
)


# ==========================================
# ファイル設定
# ==========================================

PREDICTION_CSV = DATA / "predictions_2025.csv"

UPCOMING_CSV = DATA / "jra_2026_upcoming_grades.csv"

CORRECT_DATES = {
    "ターコイズS": "2026-12-19",
    "朝日杯フューチュリティS": "2026-12-20",
    "阪神C": "2026-12-26",
    "有馬記念": "2026-12-27",
    "ホープフルS": "2026-12-26"
}


# ==========================================
# データ読み込み
# ==========================================

@st.cache_data
def load_predictions(version):

    df = pd.read_csv(
        PREDICTION_CSV,
        dtype={"race_id": str},
        encoding="utf-8-sig"
    )

    df["日付"] = pd.to_datetime(
        df["日付"],
        errors="coerce"
    )

    return df


@st.cache_data
def load_upcoming(version):

    df = pd.read_csv(
        UPCOMING_CSV,
        encoding="utf-8-sig"
    )

    df["開催日"] = pd.to_datetime(
        df["開催日"],
        errors="coerce"
    )

    for name, date in CORRECT_DATES.items():

        mask = (
            (df["レース名"] == name)
            &
            (df["開催日"].dt.year == 2026)
        )

        df.loc[mask, "開催日"] = pd.Timestamp(date)

    return df.dropna(
        subset=["開催日"]
    ).sort_values("開催日")


@st.cache_data
def load_history_data(version):

    return read_history()


@st.cache_resource
def load_future_model(path, version):

    return joblib.load(path)


@st.cache_data(ttl=300)
def load_entries(race_id):

    return fetch_entries(race_id)


# ==========================================
# グラフ表示
# ==========================================

def show_prediction_chart(df):

    chart_df = df.sort_values(
        "予測勝率(%)",
        ascending=False
    ).copy()

    chart_df["表示名"] = (
        chart_df["馬番"].astype(str)
        + " "
        + chart_df["馬名"].astype(str)
    )

    chart_df["勝率表示"] = (
        chart_df["予測勝率(%)"]
        .map(lambda x: f"{x:.1f}%")
    )

    max_value = chart_df["予測勝率(%)"].max()

    axis_max = max(
        10,
        np.ceil(max_value * 1.25 / 5) * 5
    )

    base = alt.Chart(chart_df).encode(

        y=alt.Y(
            "表示名:N",
            sort=chart_df["表示名"].tolist(),
            title=None,
            axis=alt.Axis(
                labelLimit=250,
                labelFontSize=13
            )
        ),

        x=alt.X(
            "予測勝率(%):Q",
            title="推定勝率（%）",
            scale=alt.Scale(
                domain=[0, axis_max]
            )
        )
    )

    bars = base.mark_bar(
        color="#28765C",
        cornerRadiusEnd=5,
        size=26
    ).encode(

        tooltip=[
            "馬番",
            "馬名",
            alt.Tooltip(
                "予測勝率(%):Q",
                format=".2f"
            )
        ]
    )

    labels = base.mark_text(
        align="left",
        dx=7,
        fontSize=13,
        fontWeight="bold"
    ).encode(
        text="勝率表示:N"
    )

    chart = (bars + labels).properties(
        height=max(220, len(chart_df) * 36)
    ).configure_view(
        strokeWidth=0
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


# ==========================================
# 数値の表示形式
# ==========================================

def format_count(value):

    if pd.isna(value):
        return "データなし"

    return f"{int(value)}回"


def format_rate(value, count=None):

    if count is not None:

        if pd.isna(count) or count == 0:
            return "データなし"

    if pd.isna(value):
        return "データなし"

    return f"{value * 100:.1f}%"


def format_rank(value, count=None):

    if count is not None:

        if pd.isna(count) or count == 0:
            return "データなし"

    if pd.isna(value):
        return "データなし"

    return f"{value:.1f}着"


# ==========================================
# 予測に使用した過去成績
# ==========================================

def show_prediction_details(df):

    st.divider()

    st.subheader("📊 予測に使用した過去成績")

    st.caption(
        "馬を選択すると、予測モデルに使用した"
        "過去成績を確認できます。"
    )

    df = df.sort_values("予測順位")

    selected = st.selectbox(
        "成績を確認する馬",
        df["馬名"].tolist(),
        key="prediction_detail_horse"
    )

    row = df[df["馬名"] == selected].iloc[0]

    horse_count = row.get("馬過去出走数", np.nan)
    jockey_count = row.get("騎手過去出走数", np.nan)

    surface_count = row.get(
        "同芝ダート過去出走数",
        row.get("同コース過去出走数", np.nan)
    )

    surface_rate = row.get(
        "芝ダート別過去勝率",
        row.get(
            "同芝ダート過去勝率",
            row.get("同コース過去勝率", np.nan)
        )
    )

    with st.container(border=True):

        st.markdown(f"### {selected}")

        col1, col2 = st.columns(2)

        col1.metric(
            "予測順位",
            f"{int(row['予測順位'])}位"
        )

        col2.metric(
            "推定勝率",
            f"{row['予測勝率(%)']:.2f}%"
        )

    st.markdown("#### 馬の過去成績")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "過去出走回数",
        format_count(horse_count)
    )

    col2.metric(
        "過去勝率",
        format_rate(
            row.get("馬過去勝率", np.nan),
            horse_count
        )
    )

    col3.metric(
        "過去3着以内率",
        format_rate(
            row.get("馬過去3着以内率", np.nan),
            horse_count
        )
    )

    col4.metric(
        "過去平均着順",
        format_rank(
            row.get("馬過去平均着順", np.nan),
            horse_count
        )
    )

    # 芝・ダート別成績
    if pd.notna(surface_count):

        st.markdown("#### コース適性")

        course = row.get("芝ダート", "コース")

        col1, col2 = st.columns(2)

        col1.metric(
            f"{course}の出走回数",
            format_count(surface_count)
        )

        col2.metric(
            f"{course}の過去勝率",
            format_rate(
                surface_rate,
                surface_count
            )
        )

    # 騎手の過去成績
    if pd.notna(jockey_count):

        st.markdown("#### 騎手の過去成績")

        st.write(f"騎手：{row.get('騎手', '不明')}")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "過去騎乗回数",
            format_count(jockey_count)
        )

        col2.metric(
            "過去勝率",
            format_rate(
                row.get("騎手過去勝率", np.nan),
                jockey_count
            )
        )

        col3.metric(
            "過去3着以内率",
            format_rate(
                row.get("騎手過去3着以内率", np.nan),
                jockey_count
            )
        )

    if pd.notna(horse_count) and horse_count < 3:

        st.warning(
            "収集期間内の出走データが少ないため、"
            "過去成績や予測結果は参考値として確認してください。"
        )

    st.caption(
        "表示された成績は予測に使用した参考情報です。"
        "各項目が予測結果に与えた影響の大きさを"
        "直接示すものではありません。"
    )


# ==========================================
# 予測結果の表
# ==========================================

def show_prediction_table(df, show_actual=False):

    columns = [
        "予測順位",
        "馬番",
        "馬名",
        "騎手",
        "人気",
        "単勝オッズ",
        "予測勝率(%)",
        "馬過去出走数",
        "馬過去勝率",
        "馬過去3着以内率"
    ]

    if show_actual:
        columns.append("着順")

    columns = [
        col for col in columns
        if col in df.columns
    ]

    table = df[columns].copy()

    for col in ["人気", "単勝オッズ"]:

        if col in table.columns:

            if table[col].isna().all():
                table = table.drop(columns=col)

    table["予測勝率(%)"] = (
        table["予測勝率(%)"]
        .map(lambda x: f"{x:.2f}%")
    )

    for col in [
        "馬過去勝率",
        "馬過去3着以内率"
    ]:

        if col in table.columns:

            table[col] = [
                format_rate(
                    value,
                    count
                )
                for value, count in zip(
                    df[col],
                    df["馬過去出走数"]
                )
            ]

    table = table.rename(
        columns={
            "予測勝率(%)": "推定勝率",
            "馬過去出走数": "過去出走回数",
            "馬過去勝率": "過去勝率",
            "馬過去3着以内率": "過去3着以内率",
            "着順": "実際の着順"
        }
    )

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True
    )


# ==========================================
# 予測結果の共通表示
# ==========================================

def show_result(df, show_actual=False):

    if df.empty:

        st.warning("予測結果がありません。")
        return

    df = df.sort_values("予測順位")

    top = df.iloc[0]

    st.subheader("🏆 予測1位")

    with st.container(border=True):

        st.markdown(f"## {top['馬名']}")

        st.metric(
            "推定勝率",
            f"{top['予測勝率(%)']:.2f}%"
        )

        if show_actual and "着順" in top.index:

            st.write(f"実際の着順：{top['着順']}")

    st.subheader("出走馬の推定勝率")

    show_prediction_chart(df)

    st.subheader("予測結果一覧")

    show_prediction_table(
        df,
        show_actual=show_actual
    )

    show_prediction_details(df)

    st.caption(
        "推定勝率はモデルの予測値をレース内で"
        "合計100%になるように調整した参考値です。"
        "実際の勝率を保証するものではありません。"
    )


# ==========================================
# 過去レース予測
# ==========================================

def show_past_prediction():

    st.subheader("過去レース予測")

    st.caption(
        "2023～2024年のデータで学習したモデルを用いて、"
        "2025年のレース結果を検証します。"
    )

    if not PREDICTION_CSV.exists():

        st.error("predictions_2025.csv が見つかりません。")
        return

    df = load_predictions(
        PREDICTION_CSV.stat().st_mtime
    )

    # モデルの予測1位
    top = df.sort_values(
        ["race_id", "予測順位", "馬番"]
    ).drop_duplicates("race_id")

    # 実際の1番人気
    favorite = df.dropna(
        subset=["人気"]
    ).sort_values(
        ["race_id", "人気", "馬番"]
    ).drop_duplicates("race_id")

    matched = top[
        ["race_id", "勝利"]
    ].merge(
        favorite[["race_id", "勝利"]],
        on="race_id",
        suffixes=("_RF", "_人気")
    )

    if not matched.empty:

        rf_accuracy = (
            matched["勝利_RF"].mean() * 100
        )

        favorite_accuracy = (
            matched["勝利_人気"].mean() * 100
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "比較対象レース数",
            f"{len(matched):,}"
        )

        col2.metric(
            "Random Forest的中率",
            f"{rf_accuracy:.2f}%"
        )

        col3.metric(
            "1番人気の的中率",
            f"{favorite_accuracy:.2f}%"
        )

    st.caption(
        "的中率は、各レースの予測1位が"
        "実際に1着となった割合です。"
        "過去レース予測では結果データのオッズを使用しています。"
    )

    st.divider()

    dates = sorted(
        df["日付"].dropna().dt.date.unique()
    )

    if not dates:
        return

    selected_date = st.selectbox(
        "開催日",
        dates,
        key="past_prediction_date"
    )

    filtered = df[
        df["日付"].dt.date == selected_date
    ]

    venue = st.selectbox(
        "競馬場",
        sorted(filtered["競馬場"].dropna().unique()),
        key="past_prediction_venue"
    )

    filtered = filtered[
        filtered["競馬場"] == venue
    ]

    race_number = st.selectbox(
        "レース番号",
        sorted(filtered["レース番号"].unique()),
        format_func=lambda x: f"{int(x)}R",
        key="past_prediction_number"
    )

    race_df = filtered[
        filtered["レース番号"] == race_number
    ].copy()

    if race_df.empty:

        st.warning("該当するレースがありません。")
        return

    show_actual = st.checkbox(
        "実際の着順を表示する",
        value=False,
        key="show_actual_rank"
    )

    show_result(
        race_df,
        show_actual=show_actual
    )


# ==========================================
# 手動入力用の出走表
# ==========================================

def create_entry_table(count):

    return pd.DataFrame({

        "馬番": list(range(1, count + 1)),

        "馬名": [""] * count,

        "騎手": [""] * count,

        "斤量": [np.nan] * count,

        "単勝オッズ": [np.nan] * count

    })


# ==========================================
# 将来レース予測
# ==========================================

def show_future_prediction():

    st.subheader("将来レース予測")

    st.caption(
        "開催予定レースの出走馬を取得し、"
        "過去の成績から勝率を推定します。"
    )

    if not UPCOMING_CSV.exists():

        st.error("開催予定レースのCSVがありません。")
        return

    df = load_upcoming(
        UPCOMING_CSV.stat().st_mtime
    )

    today = datetime.now(
        ZoneInfo("Asia/Tokyo")
    ).date()

    requested = st.session_state.pop(
        "prediction_requested_race",
        None
    )

    # 開催予定レースから移動した場合
    if requested is not None:

        matched = df[
            (df["レース名"] == requested["レース名"])
            &
            (df["競馬場"] == requested["競馬場"])
        ]

        if not matched.empty:

            index = matched.index[0]

            if df.loc[index, "開催日"].date() < today:

                st.session_state.show_finished_races = True

            st.session_state.future_prediction_race = index

        else:

            st.warning(
                "指定されたレースが見つかりませんでした。"
            )

    show_finished = st.checkbox(
        "開催日を過ぎたレースも表示する",
        key="show_finished_races"
    )

    if not show_finished:

        df = df[
            df["開催日"].dt.date >= today
        ]

    if df.empty:

        st.warning("開催予定レースがありません。")
        return

    race_indexes = df.index.tolist()

    if (
        st.session_state.get(
            "future_prediction_race"
        ) not in race_indexes
    ):

        st.session_state.future_prediction_race = (
            race_indexes[0]
        )

    selected = st.selectbox(
        "レース名",
        race_indexes,
        format_func=lambda i: (
            f"{df.loc[i, '開催日']:%m/%d} "
            f"{df.loc[i, 'レース名']} "
            f"({df.loc[i, 'グレード']})"
        ),
        key="future_prediction_race"
    )

    race = df.loc[selected].to_dict()

    race_name = race["レース名"]

    race_key = (
        f"{race['開催日']:%Y%m%d}_"
        f"{race['競馬場']}_"
        f"{race_name}"
    )

    # レース概要
    with st.container(border=True):

        st.markdown(f"### {race_name}")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "競馬場",
            race["競馬場"]
        )

        col2.metric(
            "コース",
            race["コース"]
        )

        col3.metric(
            "距離",
            f"{int(race['距離(m)'])}m"
        )

        st.caption(
            f"出走条件：{race['出走条件']}"
        )

    st.subheader("出走予定馬の入力")

    input_mode = st.radio(
        "入力方法",
        ["出馬表から自動取得", "手動入力"],
        horizontal=True,
        key=f"input_mode_{race_key}"
    )

    fetch_key = f"fetched_entries_{race_key}"

    revision_key = f"entry_revision_{race_key}"

    if input_mode == "出馬表から自動取得":

        if race_name not in RACE_IDS:

            st.info(
                "このレースは自動取得に未対応です。"
                "手動入力を利用してください。"
            )

            return

        if st.button(
            "出馬表を取得する",
            key=f"fetch_{race_key}",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "出馬表を取得しています..."
                ):

                    fetched = load_entries(
                        RACE_IDS[race_name]
                    )

                if fetched.empty:

                    st.warning(
                        "出走馬情報が取得できませんでした。"
                    )

                    return

                st.session_state[fetch_key] = fetched

                st.session_state[revision_key] = (
                    st.session_state.get(
                        revision_key,
                        0
                    ) + 1
                )

                st.session_state.pop(
                    "future_prediction_result",
                    None
                )

                st.success(
                    f"{len(fetched)}頭の出走馬を取得しました。"
                )

            except Exception as e:

                st.error(f"出馬表の取得に失敗しました：{e}")
                return

        if fetch_key not in st.session_state:

            st.info(
                "出馬表を取得するボタンを押してください。"
            )
            return

        entries = st.session_state[fetch_key].copy()

        revision = st.session_state.get(
            revision_key,
            0
        )

        editor_key = (
            f"auto_{race_key}_{revision}"
        )

        if len(entries) > 18:

            st.warning(
                "出走馬が未確定の可能性があります。"
                "確定した出走馬を確認してください。"
            )

        if entries["単勝オッズ"].isna().any():

            st.info(
                "単勝オッズが未取得のため、"
                "入力がない場合はオッズなしモデルを使用します。"
            )

    else:

        count = st.number_input(
            "出走頭数",
            min_value=2,
            max_value=18,
            value=16,
            step=1,
            key=f"entry_count_{race_key}"
        )

        entries = create_entry_table(int(count))

        editor_key = (
            f"manual_{race_key}_{count}"
        )

    # 入力フォーム
    with st.form(
        key=f"future_form_{editor_key}"
    ):

        condition = st.selectbox(
            "想定する馬場状態",
            ["良", "稍重", "重", "不良"]
        )

        edited = st.data_editor(

            entries,

            hide_index=True,

            use_container_width=True,

            key=f"editor_{editor_key}",

            num_rows=(
                "dynamic"
                if input_mode == "出馬表から自動取得"
                else "fixed"
            ),

            column_config={

                "馬番": st.column_config.NumberColumn(
                    "馬番",
                    min_value=1,
                    max_value=18,
                    step=1
                ),

                "馬名": st.column_config.TextColumn(
                    "馬名"
                ),

                "騎手": st.column_config.TextColumn(
                    "騎手"
                ),

                "斤量": st.column_config.NumberColumn(
                    "斤量",
                    format="%.1f"
                ),

                "単勝オッズ": st.column_config.NumberColumn(
                    "想定単勝オッズ",
                    min_value=1.0,
                    format="%.1f"
                )
            }
        )

        submitted = st.form_submit_button(
            "勝率を予測する",
            use_container_width=True
        )

    # ======================================
    # 勝率予測実行
    # ======================================

    if submitted:

        st.session_state.pop(
            "future_prediction_result",
            None
        )

        odds = pd.to_numeric(
            edited["単勝オッズ"],
            errors="coerce"
        )

        has_odds = (
            odds.notna().all()
            and np.isfinite(odds).all()
            and (odds >= 1.0).all()
        )

        if has_odds:

            model_path = MODEL_PATH

            model_name = "オッズありモデル"

        else:

            model_path = NO_ODDS_MODEL_PATH

            model_name = "オッズなしモデル"

        if not model_path.exists():

            st.error(
                f"学習済みモデルがありません："
                f"{model_path.name}"
            )

            return

        try:

            with st.spinner(
                "過去成績を分析して勝率を予測しています..."
            ):

                bundle = load_future_model(
                    str(model_path),
                    model_path.stat().st_mtime
                )

                history_path = (
                    DATA / "2023_2025_all_races.csv"
                )

                history = load_history_data(
                    history_path.stat().st_mtime
                )

                race["馬場状態"] = condition

                result = predict_future(
                    edited,
                    race,
                    history,
                    bundle
                )

                st.session_state[
                    "future_prediction_result"
                ] = {

                    "editor_key": editor_key,

                    "result": result,

                    "model_name": model_name,

                    "condition": condition,

                    "last_date": bundle.get(
                        "last_date"
                    ),

                    "accuracy": bundle.get(
                        "accuracy_2025"
                    ),

                    "evaluation_races": bundle.get(
                        "evaluation_races"
                    )
                }

        except Exception as e:

            st.error(f"予測に失敗しました：{e}")

    # ======================================
    # 将来レースの予測結果
    # ======================================

    saved = st.session_state.get(
        "future_prediction_result"
    )

    if saved is None:
        return

    if saved["editor_key"] != editor_key:
        return

    st.divider()

    st.success("勝率予測が完了しました。")

    st.write(
        f"使用モデル：{saved['model_name']}"
    )

    st.write(
        f"想定馬場状態：{saved['condition']}"
    )

    if saved["accuracy"] is not None:

        st.metric(
            "2025年の検証的中率",
            f"{saved['accuracy']:.2f}%"
        )

        st.caption(
            f"評価対象："
            f"{saved['evaluation_races']}レース"
        )

    st.info(
        f"過去成績の集計期間は"
        f"2023年から{saved['last_date']}までです。"
        "2026年以降の戦績は反映されていません。"
    )

    show_result(
        saved["result"],
        show_actual=False
    )


# ==========================================
# 勝率予測メイン画面
# ==========================================

def show_prediction():

    st.title("📈 勝率予測")

    modes = [
        "過去レース予測",
        "将来レース予測"
    ]

    if st.session_state.get(
        "prediction_requested_race"
    ) is not None:

        st.session_state.prediction_mode = (
            "将来レース予測"
        )

    if st.session_state.get(
        "prediction_mode"
    ) not in modes:

        st.session_state.prediction_mode = modes[0]

    mode = st.radio(
        "予測方法",
        modes,
        horizontal=True,
        key="prediction_mode"
    )

    st.divider()

    if mode == "過去レース予測":

        show_past_prediction()

    else:

        show_future_prediction()