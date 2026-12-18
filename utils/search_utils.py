import unicodedata
from pathlib import Path

import streamlit as st
from streamlit_searchbox import st_searchbox
from pykakasi import kakasi


# ==========================================
# 騎手名の読み補正
# ==========================================

JOCKEY_READINGS = {
    "武豊": "たけゆたか",
    "川田": "かわだ",
    "川田将雅": "かわだゆうが",
    "戸崎圭": "とさきけいた",
    "戸崎圭太": "とさきけいた",
    "坂井": "さかい",
    "坂井瑠星": "さかいりゅうせい",
    "岩田望": "いわたみらい",
    "岩田康": "いわたやすなり",
    "横山武": "よこやまたけし",
    "横山和": "よこやまかずお",
    "横山典": "よこやまのりひろ",
    "松山": "まつやま",
    "鮫島駿": "さめしまかつま",
    "菅原明": "すがわらあきら",
    "津村": "つむら",
    "田辺": "たなべ",
    "幸": "みゆき",
    "団野": "だんの",
    "荻野極": "おぎのきわむ",
    "西村淳": "にしむらあつや",
    "斎藤": "さいとう",
    "佐々木": "ささき",
    "丹内": "たんない",
    "浜中": "はまなか",
    "池添": "いけぞえ",
    "北村友": "きたむらゆういち",
    "北村宏": "きたむらひろし",
}


# ==========================================
# 文字の正規化
# ==========================================

def normalize_name(value):

    value = unicodedata.normalize(
        "NFKC",
        str(value)
    ).casefold()

    result = []

    for char in value:

        if char.isspace():
            continue

        # ひらがなをカタカナに統一
        if "\u3041" <= char <= "\u3096":

            result.append(
                chr(ord(char) + 0x60)
            )

        elif char in ("\u309d", "\u309e"):

            result.append(
                chr(ord(char) + 0x60)
            )

        else:

            result.append(char)

    return "".join(result)


# ==========================================
# CSVの更新確認
# ==========================================

def get_data_version():

    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "2023_2025_all_races.csv"
    )

    if path.exists():

        stat = path.stat()

        return (
            stat.st_mtime_ns,
            stat.st_size
        )

    return (0, 0)


# ==========================================
# 検索用データの作成
# ==========================================

@st.cache_resource(show_spinner=False)
def create_search_index(_df, column, data_version):

    search_index = []

    counts = (
        _df[column]
        .dropna()
        .astype(str)
        .value_counts()
    )

    converter = kakasi() if column == "騎手" else None

    readings = {
        normalize_name(name): reading
        for name, reading in JOCKEY_READINGS.items()
    }

    for name, count in counts.items():

        normalized = normalize_name(name)

        search_words = {normalized}

        # 騎手名の読み仮名を登録
        if column == "騎手":

            if normalized in readings:

                reading = readings[normalized]

            else:

                converted = converter.convert(name)

                reading = "".join(
                    item["hira"]
                    for item in converted
                )

            search_words.add(
                normalize_name(reading)
            )

        search_index.append(
            (
                name,
                tuple(search_words),
                int(count)
            )
        )

    # 出走・騎乗回数が多い順
    search_index.sort(
        key=lambda x: (-x[2], x[0])
    )

    return tuple(search_index)


# ==========================================
# 検索候補の取得
# ==========================================

def find_candidates(query, search_index):

    query = normalize_name(query or "")

    if not query:
        return []

    prefix_matches = []
    partial_matches = []

    for name, search_words, count in search_index:

        # 前方一致を優先
        if any(
            word.startswith(query)
            for word in search_words
        ):

            if len(prefix_matches) < 50:

                prefix_matches.append(name)

        # 部分一致
        elif any(
            query in word
            for word in search_words
        ):

            if len(partial_matches) < 50:

                partial_matches.append(name)

        if len(prefix_matches) >= 50:
            break

    return (
        prefix_matches + partial_matches
    )[:50]


# ==========================================
# 予測検索ボックス
# ==========================================

def search_name(df, column, key):

    search_index = create_search_index(
        df,
        column,
        get_data_version()
    )

    status_key = f"{key}_search_status"

    # 検索状態の初期化
    if status_key not in st.session_state:

        st.session_state[status_key] = {
            "query": "",
            "count": 0
        }

    # 検索処理
    def search_function(searchterm):

        candidates = find_candidates(
            searchterm,
            search_index
        )

        st.session_state[status_key] = {
            "query": searchterm or "",
            "count": len(candidates)
        }

        return candidates

    # 検索状態をリセット
    def reset_search():

        st.session_state[status_key] = {
            "query": "",
            "count": 0
        }

    # 検索ボックス
    selected = st_searchbox(

        search_function,

        label=f"{column}を検索",

        placeholder="名前の一部を入力してください",

        default=None,

        default_options=[],

        debounce=300,

        clear_on_submit=False,

        reset_function=reset_search,

        key=f"{key}_autocomplete"

    )

    # 検索状態の取得
    status = st.session_state[status_key]

    query = status["query"]
    count = status["count"]

    # 検索候補の案内
    if selected is None and normalize_name(query):

        if count == 0:

            st.warning(
                "該当する名前が見つかりませんでした。"
            )

            st.caption(
                "名前の一部で検索するか、"
                "入力した文字を確認してください。"
                "収録データは2023～2025年のレースです。"
            )

        else:

            st.caption(
                f"検索候補：{count}件"
                + ("（最大50件）" if count == 50 else "")
            )

    return selected