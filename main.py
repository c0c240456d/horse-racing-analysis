
import streamlit as st


# ==========================================
# アプリの基本設定
# ==========================================

st.set_page_config(
    page_title="競馬データ分析ツール",
    page_icon="🐎",
    layout="wide",
    initial_sidebar_state="expanded"
)


from yougo import show_glossary
from pages.mainmenu import show_mainmenu
from views.uprece import show_upcoming_races
from views.horse_search import show_horse_search
from views.jockey_search import show_jockey_search
from views.comparison import show_comparison
from views.condition_search import show_condition_search


# ==========================================
# 検索方法
# ==========================================

SEARCH_TYPES = [
    "馬検索",
    "騎手検索",
    "過去レース検索",
    "条件別検索",
    "馬・騎手比較"
]


# ==========================================
# 画面状態の初期化
# ==========================================

if "page" not in st.session_state:

    st.session_state.page = "メインダッシュボード"


if st.session_state.get("search_type") not in SEARCH_TYPES:

    st.session_state.search_type = "馬検索"


# ==========================================
# 画面切り替え用関数
# ==========================================

def change_page(page, search_type=None):

    st.session_state.page = page

    if search_type is not None:

        st.session_state.search_type = search_type


def sync_search_type():

    st.session_state.search_type = (
        st.session_state.search_method_widget
    )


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
    with st.expander(
        "🔍 検索",
        expanded=True
    ):

        for search_type in SEARCH_TYPES:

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
# メインダッシュボード
# ==========================================

if st.session_state.page == "メインダッシュボード":

    show_mainmenu()


# ==========================================
# 検索画面
# ==========================================

elif st.session_state.page == "検索":

    # 条件別検索は独立した画面として表示
    if st.session_state.search_type == "条件別検索":

        show_condition_search()

    else:

        st.title("🔍 検索")

        # 検索方法の選択状態を同期
        st.session_state.search_method_widget = (
            st.session_state.search_type
        )

        selected = st.selectbox(
            "検索方法",
            SEARCH_TYPES,
            key="search_method_widget",
            on_change=sync_search_type
        )

        # 条件別検索への切り替え
        if selected == "条件別検索":

            st.session_state.search_type = selected
            st.rerun()

        # 比較画面の重複した見出しを防ぐ
        if selected != "馬・騎手比較":

            st.subheader(selected)

        # ----------------------------------
        # 馬検索
        # ----------------------------------

        if selected == "馬検索":

            show_horse_search()

        # ----------------------------------
        # 騎手検索
        # ----------------------------------

        elif selected == "騎手検索":

            show_jockey_search()

        # ----------------------------------
        # 馬・騎手比較
        # ----------------------------------

        elif selected == "馬・騎手比較":

            show_comparison()

        # ----------------------------------
        # 過去レース検索
        # ----------------------------------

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

            st.info(
                "過去レース検索機能は今後実装します。"
            )


# ==========================================
# 開催予定レース画面
# ==========================================

elif st.session_state.page == "開催予定レース":

    show_upcoming_races()


# ==========================================
# 用語集画面
# ==========================================

elif st.session_state.page == "用語集":

    show_glossary()
