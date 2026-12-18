import streamlit as st
import altair as alt

from utils.data_loader import load_data
from utils.comparison_state import show_comparison_actions
from utils.search_utils import search_name

from views.horse_search import (
    apply_horse_style,
    show_hero,
    basic_metrics,
    pct,
    sort_history,
    valid_results,
    calculate_results,
    show_result_table,
    show_rate_chart,
    show_readable_chart,
    show_history,
    show_rank_chart,
    show_popularity_summary,
    trend_comment,
    GREEN
)


# ==========================================
# 騎手検索画面
# ==========================================

def show_jockey_search():

    apply_horse_style()

    df = load_data()

    # ======================================
    # 騎手名の予測検索
    # ======================================

    jockey_name = search_name(
        df,
        column="騎手",
        key="jockey_search"
    )

    if jockey_name is None:

        st.info(
            "検索したい騎手の名前を入力してください。"
        )

        return

    jockey_df = sort_history(
        df[df["騎手"] == jockey_name]
    )

    valid = valid_results(jockey_df)

    # トップバナー
    show_hero(
        "JOCKEY ANALYTICS",
        f"🏇 {jockey_name}"
    )

    # 比較リスト
    show_comparison_actions(
        "騎手",
        jockey_name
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
        "集計騎乗回数"
    )

    if len(valid) < 30:

        st.info(
            "騎乗データが少ないため、"
            "分析結果は参考値です。"
        )

    # ======================================
    # 分析結果のまとめ
    # ======================================

    with st.container(border=True):

        st.markdown("### 分析結果のまとめ")

        st.write(
            f"集計期間内に{len(valid):,}回の騎乗があり、"
            f"勝率は{pct(valid['勝利'].mean())}、"
            f"3着以内率は{pct(valid['3着以内'].mean())}です。"
        )

        course = calculate_results(
            valid,
            "競馬場",
            "騎乗回数"
        )

        course = course[
            course["騎乗回数"] >= 30
        ].dropna(subset=["勝率"])

        if not course.empty:

            best = course[
                course["勝率"] == course["勝率"].max()
            ]

            for _, row in best.iterrows():

                st.write(
                    "30回以上騎乗した競馬場の中では、"
                    f"{row['競馬場']}の勝率が最も高く、"
                    f"{row['勝率']:.1f}%です"
                    f"（{int(row['騎乗回数'])}回騎乗）。"
                )

        trend_comment(valid, 30)

        st.caption(
            "騎乗馬の能力や人気も成績に影響するため、"
            "騎手の能力だけを評価した結果ではありません。"
        )

    # ======================================
    # タブ設定
    # ======================================

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "直近成績",
        "年別成績",
        "条件別成績",
        "人気分析",
        "騎乗履歴"
    ])

    # ======================================
    # タブ1：直近成績
    # ======================================

    with tab1:

        st.subheader("直近の成績")

        n = st.selectbox(
            "表示する騎乗回数",
            [10, 30, 50, 100],
            index=1,
            format_func=lambda x: f"直近{x}走",
            key="jockey_recent_count"
        )

        recent = valid.head(n)

        st.caption(
            f"直近{len(recent)}走の集計"
        )

        basic_metrics(
            recent,
            "集計騎乗回数",
            recent=True
        )

        st.markdown("### 着順の推移")

        show_rank_chart(
            recent,
            jockey=True
        )

        show_history(
            recent,
            [
                "日付",
                "馬名",
                "競馬場",
                "芝ダート",
                "距離",
                "着順",
                "人気"
            ]
        )

    # ======================================
    # タブ2：年別成績
    # ======================================

    with tab2:

        st.subheader("年別成績")

        yearly_data = valid.copy()

        yearly_data["年"] = (
            yearly_data["日付"].dt.year
        )

        yearly = calculate_results(
            yearly_data,
            "年",
            "騎乗回数"
        )

        show_result_table(yearly)

        show_rate_chart(
            yearly,
            "年",
            "騎乗回数"
        )

    # ======================================
    # タブ3：条件別成績
    # ======================================

    with tab3:

        st.subheader("条件別成績")

        condition = st.selectbox(
            "分析する条件",
            [
                "競馬場",
                "芝ダート",
                "距離",
                "馬場状態",
                "厩舎"
            ],
            key="jockey_condition"
        )

        min_count = st.slider(
            "グラフに表示する最低騎乗回数",
            1,
            100,
            10,
            key="jockey_condition_min"
        )

        result = calculate_results(
            valid,
            condition,
            "騎乗回数"
        )

        show_result_table(result)

        graph_result = result[
            result["騎乗回数"] >= min_count
        ]

        if len(graph_result) > 20:

            graph_result = graph_result.sort_values(
                "勝率",
                ascending=False
            ).head(20)

            st.caption(
                "指定した騎乗回数を満たす中で、"
                "勝率上位20件を表示しています。"
            )

        show_rate_chart(
            graph_result,
            condition,
            "騎乗回数"
        )

        st.caption(
            "騎乗回数が少ない条件の成績は参考値です。"
        )

    # ======================================
    # タブ4：人気分析
    # ======================================

    with tab4:

        st.subheader("人気別成績")

        popularity = calculate_results(
            valid.dropna(subset=["人気"]),
            "人気",
            "騎乗回数"
        )

        if popularity.empty:

            st.info(
                "人気に関するデータがありません。"
            )

        else:

            show_result_table(popularity)

            min_count = st.slider(
                "グラフに表示する最低騎乗回数",
                1,
                100,
                10,
                key="jockey_popularity_min"
            )

            graph = popularity[
                popularity["騎乗回数"] >= min_count
            ].melt(

                id_vars=[
                    "人気",
                    "騎乗回数"
                ],

                value_vars=[
                    "勝率",
                    "3着以内率"
                ],

                var_name="指標",
                value_name="割合"

            ).dropna(subset=["割合"])

            if graph.empty:

                st.info(
                    "指定した騎乗回数を満たす"
                    "データがありません。"
                )

            else:

                chart = alt.Chart(graph).mark_line(
                    point=True,
                    strokeWidth=3
                ).encode(

                    x=alt.X(
                        "人気:Q",
                        title="人気順位",
                        axis=alt.Axis(
                            format="d",
                            tickMinStep=1,
                            tickCount=7,
                            labelAngle=0,
                            labelOverlap="greedy"
                        ),
                        scale=alt.Scale(zero=False)
                    ),

                    y=alt.Y(
                        "割合:Q",
                        title="割合（%）",
                        scale=alt.Scale(
                            domain=[0, 100]
                        )
                    ),

                    color=alt.Color(
                        "指標:N",
                        scale=alt.Scale(
                            domain=[
                                "勝率",
                                "3着以内率"
                            ],
                            range=[
                                GREEN,
                                "#47818c"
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
                            "人気:Q",
                            format="d"
                        ),
                        "指標:N",
                        alt.Tooltip(
                            "割合:Q",
                            format=".1f"
                        ),
                        "騎乗回数:Q"
                    ]

                ).properties(height=340)

                show_readable_chart(chart)

            st.caption(
                "表には全人気順位を表示し、"
                "グラフは最低騎乗回数以上の"
                "データのみ表示しています。"
            )

            st.divider()

            st.subheader(
                "人気と実際の着順"
            )

            show_popularity_summary(valid)

    # ======================================
    # タブ5：騎乗履歴
    # ======================================

    with tab5:

        st.subheader("過去の騎乗結果")

        history = jockey_df.copy()

        history["年"] = (
            history["日付"].dt.year
        )

        years = sorted(
            history["年"]
            .dropna()
            .astype(int)
            .unique()
            .tolist()
        )

        selected_years = st.multiselect(
            "表示する年度",
            years,
            default=years,
            key=f"jockey_history_years_{jockey_name}"
        )

        history = history[
            history["年"].isin(selected_years)
        ]

        show_history(
            history,
            [
                "日付",
                "馬名",
                "競馬場",
                "レース番号",
                "芝ダート",
                "距離",
                "馬場状態",
                "着順",
                "人気",
                "単勝オッズ"
            ]
        )

        st.caption(
            f"表示対象の騎乗データ：{len(history):,}件"
        )