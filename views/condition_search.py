from pathlib import Path

import pandas as pd
import streamlit as st


CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "2023_2025_all_races.csv"
PRIOR_STRENGTH = 4  # 2024・2025年の検証結果を踏まえた試験採用値
WIN_WEIGHT = 0.5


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


def show_race_detail(df, race_id):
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


def show_horse_analysis(filtered):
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

    # 対象データ数を明示し、検索条件を厳しくした場合の限界を示す。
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

    st.markdown("#### 📊 上位馬の評価比較")
    st.bar_chart(
        ranked.head(10).set_index("馬名")[["実績評価値"]],
        horizontal=True,
        x_label="総合実績評価値",
        y_label="馬名",
    )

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

    filtered = filter_races(df, st.session_state.condition_filters)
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
            show_race_detail(filtered, race_summary.iloc[index]["race_id"])
    else:
        st.caption("レースを選択すると、ここに詳細が表示されます。")

    st.divider()
    show_horse_analysis(filtered)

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
