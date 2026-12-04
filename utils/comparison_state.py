
import streamlit as st

MAX_SELECTIONS = 4


# 比較リストの取得
def get_saved(mode):
    return list(
        st.session_state.get(
            f"saved_comparison_{mode}", []
        )
    )


# 比較リストの保存
def set_saved(mode, names):
    st.session_state[f"saved_comparison_{mode}"] = (
        list(dict.fromkeys(names))[:MAX_SELECTIONS]
    )


# 比較対象の追加
def add_target(mode, name):

    names = get_saved(mode)

    if name not in names and len(names) < MAX_SELECTIONS:
        names.append(name)

    set_saved(mode, names)


# 比較対象の削除
def remove_target(mode, name):

    set_saved(
        mode,
        [item for item in get_saved(mode) if item != name]
    )


# 比較画面へ移動
def move_to_comparison(mode):

    st.session_state.saved_comparison_mode = mode
    st.session_state.page = "検索"
    st.session_state.search_type = "馬・騎手比較"


# ==========================================
# 検索画面の比較リスト
# ==========================================

def show_comparison_actions(mode, name):

    names = get_saved(mode)

    unit = "頭" if mode == "馬" else "人"

    with st.container(border=True):

        st.markdown("### ⚖️ 比較リスト")

        col1, col2 = st.columns(2)

        with col1:

            st.button(
                "✓ 比較リストに追加済み"
                if name in names
                else "＋ 比較対象に追加",

                key=f"add_{mode}",

                disabled=(
                    name in names
                    or len(names) >= MAX_SELECTIONS
                ),

                on_click=add_target,
                args=(mode, name),
                use_container_width=True
            )

        with col2:

            st.button(
                "比較画面へ移動 →",
                key=f"move_comparison_{mode}",
                disabled=not names,
                on_click=move_to_comparison,
                args=(mode,),
                use_container_width=True
            )

        st.caption(
            f"比較リスト：{len(names)}/{MAX_SELECTIONS}{unit}"
        )

        if not names:

            st.caption(
                "気になる対象を追加してください。"
            )

        elif len(names) >= MAX_SELECTIONS:

            st.caption(
                "比較できる対象は最大4件です。"
            )

        for i, item in enumerate(names):

            left, right = st.columns([5, 1])

            with left:
                st.write(item)

            with right:

                st.button(
                    "削除",
                    key=f"remove_{mode}_{i}",
                    on_click=remove_target,
                    args=(mode, item)
                )


# ==========================================
# 比較画面の選択状態
# ==========================================

def save_mode():

    st.session_state.saved_comparison_mode = (
        st.session_state.comparison_mode_widget
    )


def save_selection(mode, key):

    set_saved(
        mode,
        st.session_state[key]
    )


def comparison_inputs(df):

    saved_mode = st.session_state.get(
        "saved_comparison_mode",
        "馬"
    )

    if saved_mode not in ("馬", "騎手"):
        saved_mode = "馬"

    st.session_state.comparison_mode_widget = saved_mode

    mode = st.radio(
        "比較する対象",
        ["馬", "騎手"],
        horizontal=True,
        key="comparison_mode_widget",
        on_change=save_mode
    )

    target = "馬名" if mode == "馬" else "騎手"

    names = sorted(
        df[target].dropna().unique().tolist()
    )

    name_set = set(names)

    widget_key = f"comparison_widget_{mode}"

    # 検索画面から追加した比較対象を復元
    saved = [
        name for name in get_saved(mode)
        if name in name_set
    ]

    set_saved(mode, saved)

    st.session_state[widget_key] = saved

    selected = st.multiselect(
        f"比較する{mode}を選択してください",
        names,
        max_selections=MAX_SELECTIONS,
        key=widget_key,
        placeholder=f"{mode}の名前を入力して検索",
        on_change=save_selection,
        args=(mode, widget_key)
    )

    return mode, selected
