import streamlit as st
from yougo import show_glossary
from pages.mainmenu import show_mainmenu
from views.uprece import show_upcoming_races
from views.condition_search import show_condition_search

# ==========================================
# アプリの基本設定
# ==========================================

st.set_page_config(
    page_title="競馬データ分析ツール",
    page_icon="🐎",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 画面状態の初期化
# ==========================================

if "page" not in st.session_state:
    st.session_state.page = "メインダッシュボード"

if "search_type" not in st.session_state:
    st.session_state.search_type = "馬検索"


# ==========================================
# 画面切り替え用関数
# ==========================================

def change_page(page, search_type=None):
    st.session_state.page = page

    if search_type is not None:
        st.session_state.search_type = search_type


# ==========================================
# サイドバー
# ==========================================

with st.sidebar:
    st.title("🐎 メニュー")

    # メインダッシュボード
    st.button(
        "🏠 メインダッシュボード",
        use_container_width=True,
        on_click=change_page,
        args=("メインダッシュボード",)
    )

    # 検索メニュー
    with st.expander("🔍 検索", expanded=True):
        for search_type in [
            "馬検索",
            "騎手検索",
            "過去レース検索",
            "条件別検索"
        ]:
            st.button(
                search_type,
                key=f"sidebar_{search_type}",
                use_container_width=True,
                on_click=change_page,
                args=("検索", search_type)
            )

    # 開催予定レース
    st.button(
        "📅 開催予定レース",
        use_container_width=True,
        on_click=change_page,
        args=("開催予定レース",)
    )

    # 用語集
    st.button(
        "📖 用語集",
        use_container_width=True,
        on_click=change_page,
        args=("用語集",)
    )


# ==========================================
# メイン画面の表示切り替え
# ==========================================

# メインダッシュボード
if st.session_state.page == "メインダッシュボード":
    show_mainmenu()


# 検索画面
elif st.session_state.page == "検索":

    search_types = [
        "馬検索",
        "騎手検索",
        "過去レース検索",
        "条件別検索"
    ]

    # 検索方法が正しく設定されているか確認
    if st.session_state.search_type not in search_types:
        st.session_state.search_type = "馬検索"

    # 条件別検索は独立した画面として表示
    if st.session_state.search_type == "条件別検索":
        show_condition_search()

    else:
        st.title("🔍 検索")

        selected = st.selectbox(
            "検索方法",
            search_types,
            index=search_types.index(
                st.session_state.search_type
            ),
            key="search_method"
        )

        st.session_state.search_type = selected

        # セレクトボックスから条件別検索を選んだ場合
        if selected == "条件別検索":
            st.rerun()

        st.subheader(selected)

        # 馬検索
        if selected == "馬検索":
            st.text_input("馬名を入力")

        # 騎手検索
        elif selected == "騎手検索":
            st.text_input("騎手名を入力")

        # 過去レース検索
        elif selected == "過去レース検索":
            st.date_input("開催日")

            st.selectbox(
                "競馬場",
                [
                    "選択してください",
                    "東京",
                    "中山",
                    "京都",
                    "阪神"
                ]
            )

        st.info("検索・分析機能は担当者が今後実装します。")


# 開催予定レース画面
elif st.session_state.page == "開催予定レース":
    show_upcoming_races()


# 用語集画面
elif st.session_state.page == "用語集":
    show_glossary()
