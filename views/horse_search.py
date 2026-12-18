import streamlit as st
import pandas as pd
import altair as alt
from html import escape

from utils.data_loader import load_data
from utils.comparison_state import show_comparison_actions


GREEN = "#20543c"
LIGHT_GREEN = "#8bc9a8"
ACCENT = "#328460"
GOLD = "#b49a64"


# ==========================================
# デザイン設定
# ==========================================

def apply_horse_style():

    st.markdown("""
    <style>

    .analysis-hero {
        background: linear-gradient(115deg, #103b30, #24624c);
        padding: clamp(18px, 3vw, 28px) clamp(16px, 3vw, 32px);
        border-radius: 16px;
        margin-bottom: 20px;
    }

    .analysis-label {
        color: #ebcf90;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 3px;
        margin-bottom: 10px;
    }

    .analysis-title {
        color: #ffffff;
        font-size: clamp(24px, 3vw, 32px);
        font-weight: 800;
        margin-bottom: 10px;
        overflow-wrap: anywhere;
    }

    .analysis-description {
        color: #d9e9e1;
        font-size: 14px;
        line-height: 1.8;
    }

    .analysis-metric {
        border: 1px solid #bad5c5;
        border-radius: 12px;
        padding: clamp(10px, 1.5vw, 18px);
        background: #f1f7f3;
        min-width: 0;
    }

    .analysis-metric-label {
        color: #64786c;
        font-size: 14px;
        margin-bottom: 8px;
    }

    .analysis-metric-name {
        color: #20543c;
        font-size: clamp(15px, 1.6vw, 18px);
        font-weight: 700;
        line-height: 1.5;
        overflow-wrap: anywhere;
    }

    .analysis-metric-value {
        color: #20543c;
        font-size: clamp(19px, 2.2vw, 28px);
        font-weight: 750;
        line-height: 1.4;
        font-variant-numeric: tabular-nums;
        overflow-wrap: anywhere;
    }

    </style>
    """, unsafe_allow_html=True)


# ==========================================
# グラフ共通設定
# ==========================================

def show_readable_chart(chart):

    chart = (
        chart.properties(
            padding={
                "left": 8,
                "right": 16,
                "top": 10,
                "bottom": 10
            }
        )
        .configure_axis(
            labelFontSize=13,
            titleFontSize=14,
            labelPadding=8,
            titlePadding=12
        )
        .configure_legend(
            labelFontSize=13,
            titleFontSize=13,
            labelLimit=220,
            padding=8,
            rowPadding=8
        )
        .configure_view(stroke=None)
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def date_axis():

    return alt.Axis(
        format="%Y/%m/%d",
        tickCount=5,
        labelAngle=0,
        labelOverlap="greedy",
        labelFlush=False
    )


# ==========================================
# トップバナー
# ==========================================

def show_hero(label, title, description=""):

    st.markdown(
        '<div class="analysis-hero">'
        f'<div class="analysis-label">{escape(label)}</div>'
        f'<div class="analysis-title">{escape(str(title))}</div>'
        f'<div class="analysis-description">{escape(description)}'
        f'{"<br>" if description else ""}'
        '集計対象：2023～2025年の取得済みレース</div>'
        '</div>',
        unsafe_allow_html=True
    )


# ==========================================
# 成績カード
# ==========================================

def metric_card(label, value, name=None):

    name_html = (
        f'<div class="analysis-metric-name">{escape(str(name))}</div>'
        if name is not None else ""
    )

    st.markdown(
        '<div class="analysis-metric">'
        f'<div class="analysis-metric-label">{escape(str(label))}</div>'
        f'{name_html}'
        f'<div class="analysis-metric-value">{escape(str(value))}</div>'
        '</div>',
        unsafe_allow_html=True
    )


def pct(value):

    return "―" if pd.isna(value) else f"{value:.1%}"


def rank_text(value):

    return "―" if pd.isna(value) else f"{value:.1f}着"


# ==========================================
# データ整理
# ==========================================

def sort_history(data):

    data = data.copy()

    data["レース番号"] = pd.to_numeric(
        data["レース番号"],
        errors="coerce"
    )

    return data.sort_values(
        ["日付", "レース番号"],
        ascending=False,
        kind="stable"
    )


def valid_results(data):

    return data.dropna(
        subset=["着順数値"]
    ).copy()


# ==========================================
# 基本成績
# ==========================================

def basic_metrics(data, count_label, recent=False):

    values = [
        ("勝率", pct(data["勝利"].mean())),
        ("3着以内率", pct(data["3着以内"].mean())),
        ("平均着順", rank_text(data["着順数値"].mean()))
    ]

    if recent:

        values = [
            ("直近" + label, value)
            for label, value in values
        ]

    else:

        values.insert(
            0,
            (count_label, f"{len(data):,}回")
        )

    for col, (label, value) in zip(
        st.columns(len(values)),
        values
    ):

        with col:

            metric_card(label, value)


# ==========================================
# 条件別成績の計算
# ==========================================

def calculate_results(
    data,
    condition,
    count_col="出走回数"
):

    result = data.groupby(condition).agg(
        **{
            count_col: ("着順数値", "count"),
            "勝率": ("勝利", "mean"),
            "3着以内率": ("3着以内", "mean"),
            "平均着順": ("着順数値", "mean")
        }
    ).reset_index()

    result[["勝率", "3着以内率"]] *= 100

    return result


# ==========================================
# 成績表
# ==========================================

def show_result_table(result):

    config = {}

    for col in result.columns:

        if col in (
            "勝率",
            "3着以内率",
            "人気を上回った割合"
        ):

            config[col] = st.column_config.NumberColumn(
                format="%.1f%%"
            )

        elif col == "平均着順":

            config[col] = st.column_config.NumberColumn(
                format="%.1f"
            )

    st.dataframe(
        result.round(1),
        hide_index=True,
        use_container_width=True,
        column_config=config
    )


# ==========================================
# 勝率・3着以内率グラフ
# ==========================================

def show_rate_chart(result, condition, count_col):

    if result.empty:

        st.info("表示できる成績データがありません。")
        return

    data = result.copy()

    data["分類"] = data[condition].astype(str)

    if condition == "距離":

        data["分類"] = (
            data[condition].astype(int).astype(str) + "m"
        )

    elif condition in ("年", "人気"):

        data["分類"] = (
            data[condition].astype(int).astype(str)
        )

    metrics = [
        "勝率",
        "3着以内率"
    ]

    graph = data.melt(
        id_vars=["分類", count_col],
        value_vars=metrics,
        var_name="指標",
        value_name="割合"
    ).dropna(
        subset=["割合"]
    )

    if graph.empty:

        st.info("割合を計算できるデータがありません。")
        return

    graph["表示値"] = graph["割合"].map(
        lambda x: f"{x:.1f}%"
    )

    # 勝率と3着以内率を別々の行に表示
    graph["表示項目"] = (
        graph["分類"] + " / " + graph["指標"]
    )

    display_order = [
        f"{label} / {metric}"
        for label in data["分類"]
        for metric in metrics
    ]

    base = alt.Chart(graph).encode(

        y=alt.Y(
            "表示項目:N",
            title=None,
            sort=display_order,
            axis=alt.Axis(
                labelLimit=300,
                labelOverlap=False
            ),
            scale=alt.Scale(
                paddingInner=0.3,
                paddingOuter=0.2
            )
        ),

        x=alt.X(
            "割合:Q",
            title="割合（%）",
            scale=alt.Scale(
                domain=[0, 125],
                nice=False
            ),
            axis=alt.Axis(
                values=[0, 25, 50, 75, 100],
                labelOverlap="greedy"
            )
        ),

        tooltip=[
            "分類:N",
            "指標:N",
            "表示値:N",
            alt.Tooltip(
                f"{count_col}:Q",
                format="d"
            )
        ]
    )

    bars = base.mark_bar(
        size=22,
        cornerRadiusEnd=4
    ).encode(

        color=alt.Color(
            "指標:N",
            scale=alt.Scale(
                domain=metrics,
                range=[GREEN, LIGHT_GREEN]
            ),
            legend=None
        )
    )

    text = base.mark_text(
        align="left",
        baseline="middle",
        dx=8,
        fontSize=13
    ).encode(
        text="表示値:N"
    )

    chart = (bars + text).properties(
        height=max(
            140,
            len(display_order) * 38
        )
    )

    show_readable_chart(chart)


# ==========================================
# レース履歴
# ==========================================

def show_history(data, columns):

    history = data.copy()

    history["日付"] = history["日付"].dt.strftime(
        "%Y-%m-%d"
    )

    st.dataframe(
        history[columns],
        hide_index=True,
        use_container_width=True
    )


# ==========================================
# 着順推移グラフ
# ==========================================

def show_rank_chart(data, jockey=False):

    chart_df = data.sort_values(
        ["日付", "レース番号"]
    ).copy()

    if chart_df.empty:
        return

    max_rank = max(
        5,
        int(chart_df["着順数値"].max())
    )

    if jockey:

        chart_df["騎乗順"] = range(
            1,
            len(chart_df) + 1
        )

        x = alt.X(
            "騎乗順:Q",
            title="騎乗順（古い順）",
            scale=alt.Scale(
                zero=False
            ),
            axis=alt.Axis(
                format="d",
                tickMinStep=1,
                tickCount=7,
                labelAngle=0,
                labelOverlap="greedy"
            )
        )

    else:

        x = alt.X(
            "日付:T",
            title="開催日",
            axis=date_axis()
        )

    tooltip = [

        alt.Tooltip(
            "日付:T",
            format="%Y-%m-%d"
        ),

        "競馬場:N",

        alt.Tooltip(
            "着順数値:Q",
            title="着順",
            format="d"
        ),

        alt.Tooltip(
            "人気:Q",
            format="d"
        )
    ]

    if jockey:

        tooltip.insert(
            1,
            "馬名:N"
        )

    chart = alt.Chart(chart_df).mark_line(
        point=True,
        color=ACCENT,
        strokeWidth=2
    ).encode(

        x=x,

        y=alt.Y(
            "着順数値:Q",
            title="着順",
            scale=alt.Scale(
                domain=[1, max_rank],
                reverse=True,
                nice=False,
                zero=False
            ),
            axis=alt.Axis(
                format="d",
                tickMinStep=1,
                tickCount=8,
                labelOverlap="greedy"
            )
        ),

        tooltip=tooltip

    ).properties(
        height=340
    )

    show_readable_chart(chart)

    st.caption(
        "グラフの上に近いほど良い着順です。"
        "ポイントにカーソルを合わせると詳細を確認できます。"
    )


# ==========================================
# 人気と実際の着順
# 円グラフから横棒グラフに変更
# ==========================================

def show_popularity_summary(data):

    data = data.dropna(
        subset=["人気"]
    ).copy()

    if data.empty:

        st.info("人気に関するデータがありません。")
        return data

    diff = (
        data["人気"] - data["着順数値"]
    )

    counts = [
        int((diff > 0).sum()),
        int((diff == 0).sum()),
        int((diff < 0).sum())
    ]

    labels = [
        "人気より良い",
        "人気通り",
        "人気より悪い"
    ]

    for col, label, count in zip(
        st.columns(3),
        labels,
        counts
    ):

        with col:

            metric_card(
                label + "着順",
                f"{count:,}回"
            )

    graph = pd.DataFrame({
        "結果": labels,
        "回数": counts
    })

    graph["割合"] = (
        graph["回数"] / len(data) * 100
    )

    graph["表示値"] = graph["割合"].map(
        lambda x: f"{x:.1f}%"
    )

    base = alt.Chart(graph).encode(

        y=alt.Y(
            "結果:N",
            title=None,
            sort=labels,
            axis=alt.Axis(
                labelLimit=200,
                labelOverlap=False
            )
        ),

        x=alt.X(
            "割合:Q",
            title="割合（%）",
            scale=alt.Scale(
                domain=[0, 125],
                nice=False
            ),
            axis=alt.Axis(
                values=[0, 25, 50, 75, 100],
                labelOverlap="greedy"
            )
        ),

        tooltip=[
            "結果:N",
            "回数:Q",
            "表示値:N"
        ]
    )

    bars = base.mark_bar(
        size=28,
        cornerRadiusEnd=4
    ).encode(

        color=alt.Color(
            "結果:N",
            scale=alt.Scale(
                domain=labels,
                range=[
                    ACCENT,
                    GOLD,
                    "#d08b85"
                ]
            ),
            legend=None
        )
    )

    text = base.mark_text(
        align="left",
        baseline="middle",
        dx=8,
        fontSize=14
    ).encode(
        text="表示値:N"
    )

    chart = (bars + text).properties(
        height=190
    )

    show_readable_chart(chart)

    st.caption(
        f"集計対象：人気と着順が確認できる{len(data):,}件。"
        "例：5番人気で2着なら人気より良い着順です。"
    )

    return data


# ==========================================
# 成績の分析コメント
# ==========================================

def trend_comment(data, n):

    if len(data) >= 2 * n:

        current = data.head(n)[
            "着順数値"
        ].mean()

        previous = data.iloc[n:2*n][
            "着順数値"
        ].mean()

        if current < previous:

            st.write(
                f"直近{n}走は、その前の{n}走より"
                "平均着順が良くなっています。"
            )

        elif current > previous:

            st.write(
                f"直近{n}走は、その前の{n}走より"
                "平均着順が悪くなっています。"
            )

        else:

            st.write(
                f"直近{n}走と、その前の{n}走の"
                "平均着順は同じです。"
            )


# ==========================================
# 馬検索画面
# ==========================================

def show_horse_search():

    apply_horse_style()

    df = load_data()

    horses = sorted(
        df["馬名"]
        .dropna()
        .unique()
        .tolist()
    )

    horse_name = st.selectbox(
        "馬名を検索",
        horses,
        index=None,
        placeholder="馬名を入力して検索",
        key="horse_search_name"
    )

    if horse_name is None:

        st.info(
            "検索したい馬の名前を入力してください。"
        )

        return

    horse_df = sort_history(
        df[df["馬名"] == horse_name]
    )

    valid = valid_results(horse_df)

    show_hero(
        "HORSE ANALYTICS",
        f"🐎 {horse_name}"
    )

    show_comparison_actions(
        "馬",
        horse_name
    )

    if valid.empty:

        st.warning(
            "分析できる成績データがありません。"
        )

        return

    # ======================================
    # 基本成績
    # ======================================

    st.subheader("基本成績")

    basic_metrics(
        valid,
        "集計出走回数"
    )

    if len(valid) < 5:

        st.info(
            "出走データが少ないため、"
            "分析結果は参考値です。"
        )

    # ======================================
    # 分析結果のまとめ
    # ======================================

    with st.container(border=True):

        st.markdown(
            "### 分析結果のまとめ"
        )

        st.write(
            f"集計期間内に{len(valid)}回の出走があり、"
            f"勝率は{pct(valid['勝利'].mean())}、"
            f"3着以内率は{pct(valid['3着以内'].mean())}です。"
        )

        if (
            len(valid) >= 5
            and valid["3着以内"].mean() >= 0.5
        ):

            st.write(
                "集計期間内の半数以上のレースで"
                "3着以内に入っています。"
            )

        elif len(valid) < 5:

            st.write(
                "出走データが少ないため、"
                "得意な条件の判断には注意が必要です。"
            )

        trend_comment(
            valid,
            5
        )

        st.caption(
            "過去の成績は今後のレース結果を"
            "保証するものではありません。"
        )

    # ======================================
    # タブ
    # ======================================

    tab1, tab2, tab3, tab4 = st.tabs([
        "直近成績",
        "条件別成績",
        "人気分析",
        "レース履歴"
    ])

    # ======================================
    # 直近成績
    # ======================================

    with tab1:

        st.subheader(
            "直近の成績"
        )

        n = st.selectbox(
            "表示する出走回数",
            [3, 5, 10, 20],
            index=1,
            format_func=lambda x: f"直近{x}走",
            key="horse_recent_count"
        )

        recent = valid.head(n)

        st.caption(
            f"直近{len(recent)}走の集計"
        )

        basic_metrics(
            recent,
            "集計出走回数",
            recent=True
        )

        st.markdown(
            "### 着順の推移"
        )

        show_rank_chart(recent)

        show_history(
            recent,
            [
                "日付",
                "競馬場",
                "芝ダート",
                "距離",
                "着順",
                "人気",
                "騎手"
            ]
        )

    # ======================================
    # 条件別成績
    # ======================================

    with tab2:

        st.subheader(
            "条件別成績"
        )

        condition = st.selectbox(
            "分析する条件",
            [
                "芝ダート",
                "距離",
                "競馬場",
                "馬場状態",
                "騎手"
            ],
            key="horse_condition"
        )

        min_count = st.slider(
            "グラフに表示する最低出走回数",
            1,
            10,
            1,
            key="horse_min_count"
        )

        result = calculate_results(
            valid,
            condition
        )

        if result.empty:

            st.warning(
                "条件別成績のデータがありません。"
            )

        else:

            show_result_table(result)

            show_rate_chart(
                result[
                    result["出走回数"] >= min_count
                ],
                condition,
                "出走回数"
            )

        st.caption(
            "出走回数が少ない条件の成績は参考値です。"
        )

    # ======================================
    # 人気分析
    # ======================================

    with tab3:

        st.subheader(
            "人気と実際の着順"
        )

        popularity = show_popularity_summary(
            valid
        )

        if not popularity.empty:

            st.markdown(
                "### 人気順位と着順の推移"
            )

            graph = popularity[
                [
                    "日付",
                    "人気",
                    "着順数値"
                ]
            ].melt(
                id_vars="日付",
                var_name="指標",
                value_name="順位"
            )

            graph["指標"] = graph[
                "指標"
            ].replace({
                "着順数値": "実際の着順"
            })

            max_rank = max(
                5,
                int(graph["順位"].max())
            )

            chart = alt.Chart(graph).mark_line(
                point=True,
                strokeWidth=3
            ).encode(

                x=alt.X(
                    "日付:T",
                    title="開催日",
                    axis=date_axis()
                ),

                y=alt.Y(
                    "順位:Q",
                    title="順位",
                    scale=alt.Scale(
                        domain=[1, max_rank],
                        reverse=True,
                        zero=False,
                        nice=False
                    ),
                    axis=alt.Axis(
                        format="d",
                        tickMinStep=1,
                        tickCount=8,
                        labelOverlap="greedy"
                    )
                ),

                color=alt.Color(
                    "指標:N",
                    scale=alt.Scale(
                        domain=[
                            "人気",
                            "実際の着順"
                        ],
                        range=[
                            GOLD,
                            ACCENT
                        ]
                    ),
                    legend=alt.Legend(
                        orient="top",
                        title=None,
                        columns=2
                    )
                ),

                strokeDash=alt.StrokeDash(
                    "指標:N",
                    legend=None
                ),

                tooltip=[

                    alt.Tooltip(
                        "日付:T",
                        format="%Y-%m-%d"
                    ),

                    "指標:N",

                    alt.Tooltip(
                        "順位:Q",
                        format="d"
                    )

                ]

            ).properties(
                height=340
            )

            show_readable_chart(chart)

            st.caption(
                "日付や順位の詳細は、グラフ上のポイントに"
                "カーソルを合わせると確認できます。"
            )

    # ======================================
    # レース履歴
    # ======================================

    with tab4:

        st.subheader(
            "過去のレース結果"
        )

        show_history(
            horse_df,
            [
                "日付",
                "競馬場",
                "レース番号",
                "芝ダート",
                "距離",
                "馬場状態",
                "着順",
                "人気",
                "単勝オッズ",
                "騎手",
                "後3F",
                "馬体重(増減)"
            ]
        )

        st.caption(
            f"取得済みレース：{len(horse_df)}件"
        )