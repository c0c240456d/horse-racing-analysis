import streamlit as st
import pandas as pd
import altair as alt

from utils.data_loader import load_data
from utils.comparison_state import comparison_inputs

from views.horse_search import (
    apply_horse_style,
    show_hero,
    sort_history,
    valid_results,
    show_result_table,
    show_rate_chart,
    show_readable_chart,
    ACCENT
)


# ==========================================
# 比較成績の計算
# ==========================================

def calculate_result(data, name):

    count = len(data)

    popularity = data.dropna(
        subset=["人気"]
    )

    return {

        "名前": name,

        "出走回数": count,

        "勝率": (
            data["勝利"].mean() * 100
            if count else float("nan")
        ),

        "3着以内率": (
            data["3着以内"].mean() * 100
            if count else float("nan")
        ),

        "平均着順": (
            data["着順数値"].mean()
            if count else float("nan")
        ),

        "人気を上回った割合": (
            (
                popularity["着順数値"]
                < popularity["人気"]
            ).mean() * 100
            if not popularity.empty
            else float("nan")
        ),

        "人気分析件数": len(popularity)

    }


# ==========================================
# 単一指標の比較グラフ
# ==========================================

def show_single_chart(
    result,
    column,
    percent=False
):

    graph = result.dropna(
        subset=[column]
    ).copy()

    if graph.empty:

        st.info("表示できるデータがありません。")
        return

    graph["表示値"] = graph[column].map(
        lambda x: (
            f"{x:.1f}%"
            if percent
            else f"{x:.1f}着"
        )
    )

    max_value = (
        125
        if percent
        else max(
            5,
            graph[column].max() * 1.3,
            graph[column].max() + 2
        )
    )

    x = alt.X(

        f"{column}:Q",

        title=column + (
            "（%）" if percent else ""
        ),

        scale=alt.Scale(
            domain=[0, max_value],
            nice=False
        ),

        axis=(
            alt.Axis(
                values=[0, 25, 50, 75, 100],
                labelOverlap="greedy"
            )
            if percent
            else alt.Axis(
                tickCount=5,
                labelOverlap="greedy"
            )
        )
    )

    tooltip = [
        "名前:N",
        "表示値:N",
        "出走回数:Q"
    ]

    if percent:

        tooltip.append(
            "人気分析件数:Q"
        )

    base = alt.Chart(graph).encode(

        y=alt.Y(
            "名前:N",
            title=None,
            sort=graph["名前"].tolist(),
            axis=alt.Axis(
                labelLimit=220,
                labelOverlap=False
            )
        ),

        x=x,

        tooltip=tooltip
    )

    bars = base.mark_bar(
        color=ACCENT,
        cornerRadiusEnd=4,
        size=28
    )

    text = base.mark_text(
        align="left",
        baseline="middle",
        dx=7,
        fontSize=13
    ).encode(
        text="表示値:N"
    )

    chart = (bars + text).properties(
        height=max(100, len(graph) * 64)
    )

    show_readable_chart(chart)


# ==========================================
# 最も良い成績を取得
# ==========================================

def get_best(
    result,
    column,
    ascending=False
):

    valid = result.dropna(
        subset=[column]
    )

    if len(valid) < 2:

        return (
            "比較データ不足",
            "―",
            "missing"
        )

    value = (
        valid[column].min()
        if ascending
        else valid[column].max()
    )

    names = valid.loc[
        valid[column] == value,
        "名前"
    ].tolist()

    tied = len(names) == len(valid)

    return (

        "全対象が同率"
        if tied
        else "、".join(names),

        f"{value:.1f}着"
        if ascending
        else f"{value:.1f}%",

        "tie" if tied else "best"
    )


# ==========================================
# 比較画面
# ==========================================

def show_comparison():

    apply_horse_style()

    df = load_data()

    show_hero(
        "COMPARISON ANALYTICS",
        "⚖️ 馬・騎手の成績比較",
        "複数の馬や騎手を選択し、"
        "過去成績や直近成績を比較できます。"
    )

    # ======================================
    # 比較対象
    # ======================================

    mode, selected = comparison_inputs(df)

    target = (
        "馬名" if mode == "馬" else "騎手"
    )

    recent_count = (
        5 if mode == "馬" else 30
    )

    min_count = (
        5 if mode == "馬" else 30
    )

    count_label = (
        "出走" if mode == "馬" else "騎乗"
    )

    if len(selected) < 2:

        st.info("比較する対象を2つ以上選択してください。")
        return

    # ======================================
    # 比較条件
    # ======================================

    with st.expander(
        "比較条件を設定する",
        expanded=False
    ):

        col1, col2 = st.columns(2)

        with col1:

            course = st.selectbox(
                "競馬場",
                ["すべて"] + sorted(
                    df["競馬場"]
                    .dropna()
                    .unique()
                    .tolist()
                ),
                key="comparison_course"
            )

            surface = st.selectbox(
                "コース",
                ["すべて"] + sorted(
                    df["芝ダート"]
                    .dropna()
                    .unique()
                    .tolist()
                ),
                key="comparison_surface"
            )

        with col2:

            distance = st.selectbox(
                "距離",
                ["すべて"] + sorted(
                    df["距離"]
                    .dropna()
                    .astype(int)
                    .unique()
                    .tolist()
                ),
                format_func=lambda x: (
                    x if x == "すべて"
                    else f"{x}m"
                ),
                key="comparison_distance"
            )

            track = st.selectbox(
                "馬場状態",
                ["すべて"] + sorted(
                    df["馬場状態"]
                    .dropna()
                    .unique()
                    .tolist()
                ),
                key="comparison_track"
            )

    # ======================================
    # 条件による絞り込み
    # ======================================

    filtered = df[
        df[target].isin(selected)
    ].copy()

    conditions = []

    for col, value in [
        ("競馬場", course),
        ("芝ダート", surface),
        ("距離", distance),
        ("馬場状態", track)
    ]:

        if value != "すべて":

            filtered = filtered[
                filtered[col] == value
            ]

            conditions.append(
                f"{value}m"
                if col == "距離"
                else str(value)
            )

    st.caption(
        "現在の比較条件："
        + (
            " / ".join(conditions)
            if conditions
            else "すべての条件"
        )
    )

    # ======================================
    # 比較データの作成
    # ======================================

    results = []

    recent_results = []

    for name in selected:

        data = valid_results(
            sort_history(
                filtered[
                    filtered[target] == name
                ]
            )
        )

        results.append(
            calculate_result(data, name)
        )

        recent_results.append(
            calculate_result(
                data.head(recent_count),
                name
            )
        )

    result = pd.DataFrame(results)

    recent_result = pd.DataFrame(
        recent_results
    )

    # ======================================
    # データ不足の確認
    # ======================================

    for _, row in result.iterrows():

        count = int(row["出走回数"])

        if count == 0:

            st.warning(
                f"{row['名前']}："
                "指定した条件の成績データがありません。"
            )

        elif count < min_count:

            st.info(
                f"{row['名前']}："
                f"{count_label}データが{count}件のため、"
                "分析結果は参考値です。"
            )

    if (result["出走回数"] > 0).sum() == 0:

        st.warning("比較できる成績データがありません。")
        return

    reliable = result[
        result["出走回数"] >= min_count
    ]

    # ======================================
    # 比較結果の概要
    # ======================================

    st.subheader("比較結果の概要")

    metrics = [
        ("最高勝率", "勝率", False),
        ("最高3着以内率", "3着以内率", False),
        ("最も良い平均着順", "平均着順", True)
    ]

    bests = []

    overview = []

    for label, field, ascending in metrics:

        name, value, status = get_best(
            reliable,
            field,
            ascending
        )

        bests.append(
            (field, name, value, status)
        )

        overview.append({

            "比較指標": label,

            "最も良い成績の対象": name,

            "成績": value

        })

    st.dataframe(
        pd.DataFrame(overview),
        hide_index=True,
        use_container_width=True,
        column_config={

            "比較指標": st.column_config.TextColumn(
                width="medium"
            ),

            "最も良い成績の対象": st.column_config.TextColumn(
                width="large"
            ),

            "成績": st.column_config.TextColumn(
                width="small"
            )

        }
    )

    st.caption(
        f"{count_label}データが{min_count}件以上の"
        "対象から概要を表示しています。"
    )

    # ======================================
    # 比較結果のまとめ
    # ======================================

    with st.container(border=True):

        st.markdown("### 比較結果のまとめ")

        if len(reliable) < 2:

            st.write(
                "集計回数が基準を満たす比較対象が"
                "2つ未満のため、優劣は判断できません。"
            )

        else:

            for field, name, value, status in bests:

                if status == "tie":

                    st.write(
                        "集計回数の基準を満たす対象の"
                        f"{field}は、すべて{value}です。"
                    )

                elif status == "best":

                    st.write(
                        f"{field}が最も良いのは"
                        f"{name}で、{value}です。"
                    )

            st.caption(
                "集計回数の基準を満たした対象のみの比較です。"
            )

        if mode == "騎手":

            st.caption(
                "騎乗馬の能力や人気なども成績に影響します。"
            )

        st.caption(
            "過去の成績による比較であり、"
            "今後のレース結果を保証するものではありません。"
        )

    # ======================================
    # 比較分析タブ
    # ======================================

    tab1, tab2, tab3 = st.tabs([
        "基本成績",
        "直近成績",
        "人気分析"
    ])

    table_columns = [
        "名前",
        "出走回数",
        "勝率",
        "3着以内率",
        "平均着順"
    ]

    # ======================================
    # 基本成績・直近成績
    # ======================================

    for tab, data, title in [

        (
            tab1,
            result,
            "基本成績の比較"
        ),

        (
            tab2,
            recent_result,
            f"直近{recent_count}走の比較"
        )

    ]:

        with tab:

            st.subheader(title)

            if tab is tab2:

                st.caption(
                    "指定した条件に一致するレースのうち、"
                    "直近の成績を比較しています。"
                )

                for _, row in data.iterrows():

                    if 0 < row["出走回数"] < recent_count:

                        st.caption(
                            f"{row['名前']}は"
                            f"直近{int(row['出走回数'])}走の"
                            "成績を使用しています。"
                        )

            show_result_table(
                data[table_columns].rename(
                    columns={
                        "出走回数": f"集計{count_label}回数"
                    }
                )
            )

            graph = data[
                data["出走回数"] > 0
            ]

            st.markdown("### 勝率・3着以内率")

            show_rate_chart(
                graph,
                "名前",
                "出走回数"
            )

            st.markdown("### 平均着順")

            show_single_chart(
                graph,
                "平均着順"
            )

            st.caption(
                "平均着順は数値が小さいほど良い成績です。"
            )

    # ======================================
    # 人気分析
    # ======================================

    with tab3:

        st.subheader("人気と実際の成績の比較")

        st.write(
            "人気順位より実際の着順が良かった"
            "割合を比較します。"
        )

        st.caption(
            "例：5番人気で2着になった場合は、"
            "人気を上回った成績として集計します。"
        )

        show_result_table(
            result[
                [
                    "名前",
                    "人気分析件数",
                    "人気を上回った割合"
                ]
            ]
        )

        show_single_chart(
            result,
            "人気を上回った割合",
            percent=True
        )

        st.caption(
            "人気や着順が不明なレースは"
            "集計から除外しています。"
            "この割合だけで馬や騎手の能力を"
            "判断することはできません。"
        )