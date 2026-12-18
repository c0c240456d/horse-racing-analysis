from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from utils.comparison_state import (
    MAX_SELECTIONS,
    add_target,
    get_saved,
    move_to_comparison,
    remove_target,
    set_saved,
)


CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "2023_2025_all_races.csv"
PRIOR_STRENGTH = 4  # 2024・2025年の検証結果を踏まえた試験採用値
WIN_WEIGHT = 0.5

GREEN = "#20543c"
FOREST_GREEN = "#2d6a4f"
LIGHT_GREEN = "#8bc9a8"
GOLD = "#c89d3c"
SILVER = "#7f918c"
BRONZE = "#b87344"


@st.cache_data(show_spinner="レースデータを読み込んでいます…")
def load_race_data():
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig", low_memory=False, dtype={"race_id": str})
    df["日付"] = pd.to_datetime(df["日付"], errors="coerce")
    df["年度"] = df["日付"].dt.year
    for column in ["距離", "着順数値", "勝利", "3着以内"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["距離数値"] = df["距離"]
    df["分析対象"] = (
        df["着順数値"].notna()
        & df["着順数値"].gt(0)
        & df["勝利"].isin([0, 1])
        & df["3着以内"].isin([0, 1])
    )
    return df


def apply_condition_style():
    st.markdown(
        """
        <style>
        .condition-hero {
          background:linear-gradient(120deg,#102d27,#245346);
          border:1px solid #476c5b;border-radius:18px;
          padding:30px 34px;margin-bottom:22px;
        }
        .condition-kicker {color:#d9c18b;font-size:12px;letter-spacing:3px;
          font-weight:700;margin-bottom:12px;}
        .condition-title {color:#fff;font-size:34px;font-weight:800;margin-bottom:8px;}
        .condition-description {color:#d0e0d7;font-size:15px;}
        .condition-section {color:#bc9859;font-size:12px;font-weight:800;
          letter-spacing:2px;margin-top:14px;margin-bottom:10px;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def section_label(number, name):
    st.markdown(
        f'<div class="condition-section">{number} / {name}</div>',
        unsafe_allow_html=True,
    )


def show_hero():
    html = (
        '<div class="condition-hero">'
        '<div class="condition-kicker">HORSE RACING ANALYTICS</div>'
        '<div class="condition-title">🔍 条件別レース検索</div>'
        '<div class="condition-description">過去のレース検索から、馬の条件別実績評価まで。</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def filter_races(df, filters):
    filtered = df
    columns = {
        "year": "年度",
        "course": "芝ダート",
        "venue": "競馬場",
        "distance": "距離数値",
        "track": "馬場状態",
        "weather": "天候",
    }
    for filter_name, column in columns.items():
        value = filters[filter_name]
        if value != "すべて":
            filtered = filtered[filtered[column] == value]
    return filtered


# ==========================================
# 比較リスト連携用コールバック・UI
# ==========================================

def add_selected_targets(mode, widget_key):
    selected = st.session_state.get(widget_key, [])
    for name in selected:
        add_target(mode, name)
    st.session_state[widget_key] = []


def clear_targets(mode):
    set_saved(mode, [])


def move_to_comparison_from_condition(mode, filters, inherit_key):
    if filters and st.session_state.get(inherit_key, False):
        st.session_state["comparison_course"] = filters.get("venue", "すべて")
        st.session_state["comparison_surface"] = filters.get("course", "すべて")
        distance = filters.get("distance", "すべて")
        st.session_state["comparison_distance"] = (
            "すべて" if distance == "すべて" else int(distance)
        )
        st.session_state["comparison_track"] = filters.get("track", "すべて")
    move_to_comparison(mode)


def format_inherited_conditions(filters):
    if not filters:
        return "すべての条件"
    parts = []
    for key, suffix in [
        ("venue", ""),
        ("course", ""),
        ("distance", "m"),
        ("track", ""),
    ]:
        value = filters.get(key, "すべて")
        if value != "すべて":
            parts.append(f"{value}{suffix}")
    return " / ".join(parts) if parts else "すべての条件"


def show_comparison_picker(mode, options, label_map, prefix, filters):
    saved = get_saved(mode)
    unit = "頭" if mode == "馬" else "人"
    remaining = MAX_SELECTIONS - len(saved)

    available = [name for name in options if name not in saved]
    select_key = f"{prefix}_{mode}_select"
    inherit_key = f"{prefix}_{mode}_inherit"

    if select_key in st.session_state:
        st.session_state[select_key] = [
            name for name in st.session_state[select_key]
            if name in available
        ][: max(0, remaining)]

    selected = st.multiselect(
        f"比較リストに追加する{mode}を選択（残り追加可能：{remaining}{unit}）",
        options=available,
        max_selections=max(1, remaining),
        format_func=lambda x: label_map.get(x, x),
        placeholder=(
            f"上限（{MAX_SELECTIONS}{unit}）に達しています"
            if remaining == 0
            else f"{mode}を選択してください"
        ),
        disabled=(remaining == 0 or not available),
        key=select_key,
    )

    st.checkbox(
        f"検索条件を比較画面に引き継ぐ（{format_inherited_conditions(filters)}）",
        value=True,
        key=inherit_key,
    )

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.button(
            "＋ 比較リストに追加",
            key=f"{prefix}_{mode}_add_btn",
            disabled=(not selected or remaining == 0),
            on_click=add_selected_targets,
            args=(mode, select_key),
            use_container_width=True,
        )
    with col2:
        st.button(
            f"{mode}の比較画面へ移動 →",
            key=f"{prefix}_{mode}_move_btn",
            disabled=not saved,
            on_click=move_to_comparison_from_condition,
            args=(mode, filters, inherit_key),
            use_container_width=True,
            type="primary",
        )
    with col3:
        st.button(
            "全削除",
            key=f"{prefix}_{mode}_clear_btn",
            disabled=not saved,
            on_click=clear_targets,
            args=(mode,),
            use_container_width=True,
        )

    st.caption(f"現在の比較リスト（{mode}）：{len(saved)}/{MAX_SELECTIONS}{unit}")
    if not saved:
        st.caption(f"気になる{mode}を追加すると、比較画面で入力せずにそのまま比較できます。")
    else:
        if len(saved) == 1:
            st.caption(f"あと1{unit}以上追加すると比較できます。")
        elif len(saved) >= MAX_SELECTIONS:
            st.caption(f"比較できる対象は最大{MAX_SELECTIONS}件です。入れ替える場合は削除してください。")

        for i, item in enumerate(saved):
            left, right = st.columns([5, 1])
            with left:
                st.write(f"・{item}")
            with right:
                st.button(
                    "削除",
                    key=f"{prefix}_{mode}_remove_{i}",
                    on_click=remove_target,
                    args=(mode, item),
                )


def show_race_detail(df, race_id, filters):
    race = df[df["race_id"] == str(race_id)].copy()
    if race.empty:
        st.warning("レース詳細が見つかりません。")
        return

    race = race.sort_values(["着順数値", "馬番"], na_position="last")
    info = race.iloc[0]
    date_text = info["日付"].strftime("%Y年%m月%d日") if pd.notna(info["日付"]) else "不明"

    st.subheader("🏇 選択したレースの詳細")
    st.caption(f"レースID：{race_id}")
    with st.container(border=True):
        st.markdown(f"### {info['競馬場']}競馬場 第{info['レース番号']}レース")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("開催日", date_text)
        c2.metric("コース", str(info["芝ダート"]))
        c3.metric("距離", f"{info['距離']}m")
        c4.metric("出走データ数", f"{len(race)}件")
        st.caption(f"馬場状態：{info['馬場状態']} ｜ 天候：{info['天候']}")

        st.markdown("#### 🏆 上位3着")
        top3 = race[race["着順数値"].isin([1, 2, 3])]
        if top3.empty:
            st.info("上位3着の記録がありません。")
        else:
            st.dataframe(
                top3[["着順", "馬名", "騎手", "人気", "タイム"]],
                hide_index=True,
                use_container_width=True,
            )

        st.markdown("#### 📋 全出走馬の結果")
        columns = [
            "着順", "枠", "馬番", "馬名", "性齢", "斤量", "騎手", "タイム",
            "着差", "人気", "単勝オッズ", "後3F", "コーナー通過順", "馬体重(増減)",
        ]
        st.dataframe(race[columns], hide_index=True, use_container_width=True)

        st.markdown("#### ⚖️ このレースの馬・騎手を比較リストに追加")
        horse_options = []
        horse_labels = {}
        jockey_options = []
        jockey_labels = {}

        for _, row in race.iterrows():
            rank_label = (
                f"{int(row['着順数値'])}着"
                if pd.notna(row["着順数値"])
                else str(row["着順"])
            )
            horse = str(row["馬名"]).strip() if pd.notna(row["馬名"]) else ""
            jockey = str(row["騎手"]).strip() if pd.notna(row["騎手"]) else ""

            if horse and horse not in horse_labels:
                horse_options.append(horse)
                jockey_suffix = f"（騎手：{jockey}）" if jockey else ""
                horse_labels[horse] = f"{rank_label}：{horse}{jockey_suffix}"

            if jockey and jockey not in jockey_labels:
                jockey_options.append(jockey)
                horse_suffix = f"（{rank_label}：{horse}）" if horse else ""
                jockey_labels[jockey] = f"{jockey}{horse_suffix}"

        tab_horse, tab_jockey = st.tabs([
            "🐎 馬を比較リストに追加",
            "🏇 騎手を比較リストに追加",
        ])
        with tab_horse:
            show_comparison_picker(
                "馬",
                horse_options,
                horse_labels,
                prefix=f"race_detail_{race_id}",
                filters=filters,
            )
        with tab_jockey:
            show_comparison_picker(
                "騎手",
                jockey_options,
                jockey_labels,
                prefix=f"race_detail_{race_id}",
                filters=filters,
            )


def calculate_horse_performance(filtered, prior_strength=PRIOR_STRENGTH):
    valid = filtered[
        filtered["分析対象"]
        & filtered["馬名"].notna()
    ].copy()
    valid = valid[valid["馬名"].astype(str).str.strip().ne("")]
    if valid.empty:
        return pd.DataFrame(), 0.0, 0.0

    baseline_win = valid["勝利"].mean()
    baseline_top3 = valid["3着以内"].mean()
    summary = valid.groupby("馬名").agg(
        **{
            "出走数": ("race_id", "count"),
            "勝利数": ("勝利", "sum"),
            "3着以内回数": ("3着以内", "sum"),
            "平均着順": ("着順数値", "mean"),
        }
    ).reset_index()
    n = summary["出走数"]
    summary["勝率"] = summary["勝利数"] / n * 100
    summary["3着以内率"] = summary["3着以内回数"] / n * 100
    summary["補正勝率"] = (summary["勝利数"] + prior_strength * baseline_win) / (n + prior_strength) * 100
    summary["補正3着以内率"] = (summary["3着以内回数"] + prior_strength * baseline_top3) / (n + prior_strength) * 100
    summary["実績評価値"] = WIN_WEIGHT * summary["補正勝率"] + (1 - WIN_WEIGHT) * summary["補正3着以内率"]

    # これらは統計的な信頼区間ではなく、単なるデータ量の目安。
    summary["データ量の目安"] = summary["出走数"].apply(
        lambda n: "少ない（1〜2戦）" if n <= 2 else "少なめ（3〜5戦）" if n <= 5 else "6戦以上"
    )
    summary = summary.sort_values(
        ["実績評価値", "補正勝率", "出走数", "馬名"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)
    return summary, baseline_win, baseline_top3


# ==========================================
# 上位馬の評価比較グラフ
# ==========================================

def rank_tier(rank):
    if rank == 1:
        return "1位"
    if rank == 2:
        return "2位"
    if rank == 3:
        return "3位"
    return "4位以下"


def show_horse_ranking_chart(ranked):
    if ranked.empty:
        st.info("グラフに表示できるデータがありません。")
        return

    with st.container(border=True):
        col_mode, col_count = st.columns([3, 2])
        with col_mode:
            chart_mode = st.radio(
                "グラフの種類",
                [
                    "評価ランキング（ロリポップ）",
                    "勝率×3着以内率マップ",
                    "勝率・3着以内率の比較",
                ],
                horizontal=True,
                key="condition_chart_mode",
            )
        with col_count:
            top_n = st.radio(
                "表示頭数",
                [5, 10, 15],
                index=1,
                horizontal=True,
                format_func=lambda x: f"上位{x}頭",
                key="condition_chart_top_n",
            )

        top_df = ranked.head(top_n).copy()
        top_df["表示名"] = top_df.apply(
            lambda r: f"{int(r['順位'])}位  {r['馬名']}", axis=1
        )
        top_df["順位区分"] = top_df["順位"].map(rank_tier)
        top_df["開始値"] = 0.0
        labels = top_df["表示名"].tolist()

        tier_scale = alt.Scale(
            domain=["1位", "2位", "3位", "4位以下"],
            range=[GOLD, SILVER, BRONZE, FOREST_GREEN],
        )

        # ----------------------------------
        # ① ロリポップチャート（メダル配色）
        # ----------------------------------
        if chart_mode == "評価ランキング（ロリポップ）":
            top_df["表示値"] = top_df.apply(
                lambda r: f"{r['実績評価値']:.1f}（{int(r['出走数'])}戦）", axis=1
            )

            max_val = float(top_df["実績評価値"].max())
            x_max = min(125.0, max(50.0, max_val * 1.32))

            y_axis = alt.Y(
                "表示名:N",
                title=None,
                sort=labels,
                axis=alt.Axis(
                    labelLimit=300,
                    labelFontSize=13,
                    labelPadding=12,
                ),
            )

            tooltips = [
                alt.Tooltip("順位:Q", title="順位", format="d"),
                alt.Tooltip("馬名:N", title="馬名"),
                alt.Tooltip("実績評価値:Q", title="総合実績評価値", format=".1f"),
                alt.Tooltip("出走数:Q", title="出走数", format="d"),
                alt.Tooltip("勝率:Q", title="実際の勝率（%）", format=".1f"),
                alt.Tooltip("3着以内率:Q", title="実際の3着以内率（%）", format=".1f"),
                alt.Tooltip("データ量の目安:N", title="データ量の目安"),
            ]

            stems = (
                alt.Chart(top_df)
                .mark_rule(strokeWidth=4, opacity=0.85)
                .encode(
                    y=y_axis,
                    x=alt.X(
                        "開始値:Q",
                        title="総合実績評価値",
                        scale=alt.Scale(domain=[0, x_max]),
                    ),
                    x2="実績評価値:Q",
                    color=alt.Color(
                        "順位区分:N",
                        scale=tier_scale,
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=tooltips,
                )
            )

            dots = (
                alt.Chart(top_df)
                .mark_circle(size=240, opacity=1.0)
                .encode(
                    y=y_axis,
                    x=alt.X(
                        "実績評価値:Q",
                        title="総合実績評価値",
                        scale=alt.Scale(domain=[0, x_max]),
                    ),
                    color=alt.Color("順位区分:N", scale=tier_scale, legend=None),
                    tooltip=tooltips,
                )
            )

            inner_dots = (
                alt.Chart(top_df)
                .mark_circle(size=55, color="#ffffff", opacity=0.95)
                .encode(
                    y=y_axis,
                    x=alt.X(
                        "実績評価値:Q",
                        title="総合実績評価値",
                        scale=alt.Scale(domain=[0, x_max]),
                    ),
                )
            )

            value_text = (
                alt.Chart(top_df)
                .mark_text(
                    align="left",
                    dx=14,
                    fontSize=13,
                    fontWeight="bold",
                )
                .encode(
                    y=y_axis,
                    x=alt.X(
                        "実績評価値:Q",
                        title="総合実績評価値",
                        scale=alt.Scale(domain=[0, x_max]),
                    ),
                    text="表示値:N",
                )
            )

            chart = (stems + dots + inner_dots + value_text).properties(
                height=max(240, len(top_df) * 46)
            )

            st.altair_chart(chart, use_container_width=True)
            st.caption(
                "1位：金 ／ 2位：銀 ／ 3位：銅 ／ 4位以下：緑。"
                "点や線にカーソルを合わせると勝率や3着以内率の詳細を確認できます。"
            )

        # ----------------------------------
        # ② 勝率 × 3着以内率 バブルマップ
        # ----------------------------------
        elif chart_mode == "勝率×3着以内率マップ":
            points = (
                alt.Chart(top_df)
                .mark_circle(
                    opacity=0.88,
                    stroke="#ffffff",
                    strokeWidth=1.5,
                )
                .encode(
                    x=alt.X(
                        "3着以内率:Q",
                        title="実際の3着以内率（%）",
                        scale=alt.Scale(domain=[0, 108]),
                    ),
                    y=alt.Y(
                        "勝率:Q",
                        title="実際の勝率（%）",
                        scale=alt.Scale(domain=[0, 108]),
                    ),
                    size=alt.Size(
                        "出走数:Q",
                        scale=alt.Scale(range=[160, 750]),
                        legend=alt.Legend(title="出走数", orient="right"),
                    ),
                    color=alt.Color(
                        "順位区分:N",
                        scale=tier_scale,
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=[
                        alt.Tooltip("順位:Q", title="順位", format="d"),
                        alt.Tooltip("馬名:N", title="馬名"),
                        alt.Tooltip("実績評価値:Q", title="総合実績評価値", format=".1f"),
                        alt.Tooltip("勝率:Q", title="実際の勝率（%）", format=".1f"),
                        alt.Tooltip("3着以内率:Q", title="実際の3着以内率（%）", format=".1f"),
                        alt.Tooltip("出走数:Q", title="出走数", format="d"),
                    ],
                )
            )

            name_labels = (
                alt.Chart(top_df)
                .mark_text(
                    align="left",
                    dx=12,
                    dy=-6,
                    fontSize=12,
                )
                .encode(
                    x=alt.X("3着以内率:Q", title="実際の3着以内率（%）"),
                    y=alt.Y("勝率:Q", title="実際の勝率（%）"),
                    text="馬名:N",
                )
            )

            chart = (points + name_labels).properties(height=400)
            st.altair_chart(chart, use_container_width=True)
            st.caption(
                "右上にある馬ほど勝率・3着以内率ともに高く、円が大きいほど出走数が多いことを表します。"
            )

        # ----------------------------------
        # ③ 勝率・3着以内率の比較（緑2色バー）
        # ----------------------------------
        else:
            melted = top_df.melt(
                id_vars=["表示名", "順位", "馬名", "出走数", "実績評価値"],
                value_vars=["勝率", "3着以内率"],
                var_name="指標",
                value_name="割合",
            )
            melted["表示値"] = melted["割合"].map(lambda x: f"{x:.1f}%")

            base = alt.Chart(melted).encode(
                y=alt.Y(
                    "表示名:N",
                    title=None,
                    sort=labels,
                    axis=alt.Axis(
                        labelLimit=300,
                        labelFontSize=13,
                        labelPadding=10,
                    ),
                ),
                yOffset="指標:N",
                x=alt.X(
                    "割合:Q",
                    title="割合（%）",
                    scale=alt.Scale(domain=[0, 118]),
                    axis=alt.Axis(values=[0, 20, 40, 60, 80, 100]),
                ),
                color=alt.Color(
                    "指標:N",
                    scale=alt.Scale(
                        domain=["勝率", "3着以内率"],
                        range=[GREEN, LIGHT_GREEN],
                    ),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=[
                    alt.Tooltip("順位:Q", title="順位", format="d"),
                    alt.Tooltip("馬名:N", title="馬名"),
                    alt.Tooltip("指標:N", title="指標"),
                    alt.Tooltip("表示値:N", title="割合"),
                    alt.Tooltip("出走数:Q", title="出走数", format="d"),
                    alt.Tooltip("実績評価値:Q", title="総合実績評価値", format=".1f"),
                ],
            )

            bars = base.mark_bar(cornerRadiusEnd=4)
            text = base.mark_text(
                align="left",
                dx=5,
                fontSize=12,
            ).encode(
                text="表示値:N"
            )

            chart = (bars + text).properties(
                height=max(240, len(top_df) * 56)
            )

            st.altair_chart(chart, use_container_width=True)
            st.caption(
                "総合実績評価値の上位馬について、実際の勝率と3着以内率を並べて表示しています。"
            )


def show_horse_analysis(filtered, filters):
    section_label("04", "HORSE PERFORMANCE ANALYSIS")
    st.subheader("🏇 条件別・馬の総合実績評価")
    st.caption("現在の検索条件に一致した過去の記録から、勝利と3着以内の実績を比較します。")

    with st.container(border=True):
        min_starts = st.slider(
            "ランキングに表示する最低出走数", 1, 10, 3, 1,
            key="horse_min_starts",
            help="同じ検索条件で記録された出走数です。出走数が少ない場合、評価が変動しやすくなります。",
        )

    summary, baseline_win, baseline_top3 = calculate_horse_performance(filtered)
    if summary.empty:
        st.info("着順などが確認できる分析対象データがありません。")
        return

    ranked = summary[summary["出走数"] >= min_starts].copy().reset_index(drop=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("分析対象の馬", f"{len(summary):,}頭")
    c2.metric("ランキング対象", f"{len(ranked):,}頭")
    c3.metric("条件全体の3着以内率", f"{baseline_top3 * 100:.1f}%")

    if len(filtered) < 100 or len(summary) < 20:
        st.warning(
            "この検索条件では分析に使えるデータが少なめです。"
            "評価順位は少数のレース結果に左右される可能性があります。"
            "条件を広げた結果とも比較してください。"
        )

    if ranked.empty:
        st.warning("最低出走数を満たす馬がいません。条件を広げるか、最低出走数を下げてください。")
        return

    small_count = int((ranked["出走数"] <= 5).sum())
    if small_count:
        st.info(
            f"ランキング対象のうち{small_count:,}頭は、この条件での出走記録が5戦以下です。"
            "データ量の目安も確認してください。"
        )

    ranked.insert(0, "順位", range(1, len(ranked) + 1))
    st.markdown("#### 🏆 総合実績評価ランキング")
    st.caption(
        "補正勝率50%＋補正3着以内率50%（補正強度4）。"
        "過去の実績を整理した指標であり、能力の確定順位や次走の予測確率ではありません。"
    )
    columns = [
        "順位", "馬名", "出走数", "勝利数", "3着以内回数", "勝率",
        "3着以内率", "実績評価値", "データ量の目安",
    ]
    st.dataframe(
        ranked[columns],
        hide_index=True,
        use_container_width=True,
        height=420,
        column_config={
            "順位": st.column_config.NumberColumn("順位", format="%d"),
            "出走数": st.column_config.NumberColumn("出走数", format="%d戦"),
            "勝利数": st.column_config.NumberColumn("勝利数", format="%d勝"),
            "3着以内回数": st.column_config.NumberColumn("3着以内", format="%d回"),
            "勝率": st.column_config.NumberColumn("実際の勝率", format="%.1f%%"),
            "3着以内率": st.column_config.NumberColumn("実際の3着以内率", format="%.1f%%"),
            "実績評価値": st.column_config.ProgressColumn(
                "総合実績評価値", min_value=0, max_value=100, format="%.1f"
            ),
        },
    )

    with st.container(border=True):
        st.markdown("#### ⚖️ ランキングの馬を比較リストに追加")
        ranking_options = ranked["馬名"].tolist()
        ranking_labels = {
            row["馬名"]: (
                f"{int(row['順位'])}位：{row['馬名']}"
                f"（評価値 {row['実績評価値']:.1f} / {int(row['出走数'])}戦）"
            )
            for _, row in ranked.iterrows()
        }
        show_comparison_picker(
            "馬",
            ranking_options,
            ranking_labels,
            prefix="horse_ranking",
            filters=filters,
        )

    st.markdown("#### 📊 上位馬の評価比較")
    show_horse_ranking_chart(ranked)

    with st.expander("📖 評価方法と注意点"):
        st.markdown(
            """
            **① 補正勝率（%）**

            `(勝利数 + 4 × 条件全体の勝率) ÷ (出走数 + 4) × 100`

            **② 補正3着以内率（%）**

            `(3着以内回数 + 4 × 条件全体の3着以内率) ÷ (出走数 + 4) × 100`

            **③ 総合実績評価値**

            `補正勝率 × 0.5 + 補正3着以内率 × 0.5`

            ※「条件全体の勝率・3着以内率」は割合（0〜1）で計算しています。

            **評価の位置づけ**

            - 出走数が少ない馬の実績を全体平均に近づける、統計的な平滑化を使用しています。
            - 補正強度4は、2024年・2025年の芝・ダート別実績検証で良好だったため試験採用しました。
            - 競馬場・距離・馬場状態を細かく合わせた場合は、検証可能なデータが少なく、4の優位性は確認できていません。
            - 50対50の配分や補正強度4が最適と証明されたわけではありません。
            - データ量の目安（1〜2戦／3〜5戦／6戦以上）は便宜的な区分であり、統計的な信頼度を保証しません。
            - 対戦相手や騎手の実力、馬の成長・衰えは直接補正していません。
            - 2023〜2025年の過去実績です。同名馬は区別できず、検索条件の異なるスコア同士の直接比較も推奨しません。
            - **このスコアは能力の確定値や将来の勝率・3着以内確率ではありません。**
            """
        )


def show_condition_search():
    apply_condition_style()
    show_hero()

    if not CSV_PATH.exists():
        st.error(f"CSVファイルが見つかりません：{CSV_PATH}")
        return

    df = load_race_data()
    if "condition_filters" not in st.session_state:
        st.session_state.condition_filters = None
    if "condition_search_version" not in st.session_state:
        st.session_state.condition_search_version = 0

    section_label("01", "SEARCH FILTERS")
    st.subheader("検索条件を設定")
    with st.container(border=True):
        with st.form("condition_search_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                years = sorted(df["年度"].dropna().astype(int).unique().tolist())
                year = st.selectbox("📅 開催年", ["すべて"] + years)
                course = st.selectbox("🏇 コース", ["すべて"] + sorted(df["芝ダート"].dropna().unique().tolist()))
            with c2:
                venue = st.selectbox("🏟️ 競馬場", ["すべて"] + sorted(df["競馬場"].dropna().unique().tolist()))
                distances = sorted(df["距離数値"].dropna().astype(int).unique().tolist())
                distance = st.selectbox("📏 距離（m）", ["すべて"] + distances)
            with c3:
                track = st.selectbox("🌱 馬場状態", ["すべて"] + sorted(df["馬場状態"].dropna().unique().tolist()))
                weather = st.selectbox("☀️ 天候", ["すべて"] + sorted(df["天候"].dropna().unique().tolist()))
            submitted = st.form_submit_button("🔍 この条件で検索する", use_container_width=True, type="primary")

    if submitted:
        st.session_state.condition_filters = {
            "year": year,
            "course": course,
            "venue": venue,
            "distance": distance,
            "track": track,
            "weather": weather,
        }
        st.session_state.condition_search_version += 1

    if st.session_state.condition_filters is None:
        st.info("条件を指定して検索ボタンを押してください。")
        return

    filters = st.session_state.condition_filters
    filtered = filter_races(df, filters)
    st.divider()
    section_label("02", "SEARCH RESULTS")
    st.subheader("検索結果")
    if filtered.empty:
        st.warning("指定条件に一致するレースはありません。")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("🏁 該当レース", f"{filtered['race_id'].nunique():,}件")
    c2.metric("🐎 出走データ", f"{len(filtered):,}件")
    c3.metric("🏆 1着データ", f"{int((filtered['勝利'] == 1).sum()):,}件")

    st.divider()
    section_label("03", "RACE LIST")
    st.subheader("🏁 該当レース一覧")
    st.caption("レースの行をクリックすると、そのレースの詳細を表示します。")

    race_summary = (
        filtered.sort_values(["日付", "race_id"], ascending=[False, False])
        .drop_duplicates("race_id")
        .copy()
    )
    horse_counts = filtered.groupby("race_id").size()
    race_summary["出走頭数"] = race_summary["race_id"].map(horse_counts)
    winner_map = (
        filtered[filtered["勝利"] == 1]
        .drop_duplicates("race_id")
        .set_index("race_id")["馬名"]
    )
    race_summary["1着馬"] = race_summary["race_id"].map(winner_map).fillna("記録なし")
    race_summary = race_summary.reset_index(drop=True)
    columns = [
        "race_id", "日付", "競馬場", "レース番号", "芝ダート", "距離",
        "馬場状態", "出走頭数", "1着馬",
    ]

    event = st.dataframe(
        race_summary[columns],
        hide_index=True,
        use_container_width=True,
        height=420,
        key=f"condition_race_table_{st.session_state.condition_search_version}",
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "race_id": st.column_config.TextColumn("レースID"),
            "日付": st.column_config.DateColumn("開催日", format="YYYY/MM/DD"),
            "レース番号": "R",
            "芝ダート": "コース",
            "距離": "距離（m）",
            "馬場状態": "馬場",
            "出走頭数": "頭数",
        },
    )
    if event.selection.rows:
        index = event.selection.rows[0]
        if 0 <= index < len(race_summary):
            st.divider()
            show_race_detail(filtered, race_summary.iloc[index]["race_id"], filters)
    else:
        st.caption("レースを選択すると、ここに詳細が表示されます。")

    st.divider()
    show_horse_analysis(filtered, filters)

    st.divider()
    section_label("05", "DATA EXPORT")
    with st.expander("📋 条件に一致した全出走馬の成績を見る"):
        columns = [
            "race_id", "日付", "競馬場", "レース番号", "芝ダート", "距離",
            "着順", "馬名", "騎手", "人気", "単勝オッズ", "タイム", "後3F",
        ]
        result = filtered[columns].sort_values(["日付", "race_id"], ascending=[False, False])
        st.dataframe(result, hide_index=True, use_container_width=True)
        st.download_button(
            "📥 検索結果をCSVでダウンロード",
            data=result.to_csv(index=False).encode("utf-8-sig"),
            file_name="condition_search_results.csv",
            mime="text/csv",
        )