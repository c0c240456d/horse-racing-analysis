import requests
import pandas as pd
import unicodedata

from bs4 import BeautifulSoup


# ==========================================
# レースID設定
# ==========================================

RACE_IDS = {

    "ターコイズS": "202606050511",

    "朝日杯フューチュリティS": "202609050611",

    "有馬記念": "202606050811",

    "ホープフルS": "202606050711"

}


# ==========================================
# 文字の整形
# ==========================================

def clean_text(value):

    return "".join(

        unicodedata.normalize(
            "NFKC",
            str(value)
        ).split()

    )


# ==========================================
# 数値への変換
# ==========================================

def to_number(value):

    return pd.to_numeric(
        clean_text(value),
        errors="coerce"
    )


# ==========================================
# 出馬表を取得
# ==========================================

def fetch_entries(race_id):

    url = (
        "https://race.netkeiba.com/race/"
        f"shutuba.html?race_id={race_id}"
    )

    headers = {
        "User-Agent": "HorseRacingAnalysisStudentProject/1.0"
    }

    response = requests.get(

        url,

        headers=headers,

        timeout=20
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.content,
        "html.parser"
    )

    # 出馬表を取得
    table = soup.select_one(
        "table.Shutuba_Table"
    )

    if table is None:

        raise ValueError(
            "出馬表が公開されていないか、"
            "取得できませんでした。"
        )

    rows = table.select("tr.HorseList")

    records = []

    # ======================================
    # 各出走馬の情報を取得
    # ======================================

    for row in rows:

        cells = row.find_all(
            "td",
            recursive=False
        )

        if len(cells) < 7:

            continue

        # 取消・除外馬は対象外
        if any(
            word in row.get_text()
            for word in ["取消", "除外"]
        ):

            continue

        # 馬番
        horse_number = to_number(
            cells[1].get_text(strip=True)
        )

        # 馬名
        horse_link = cells[3].find("a")

        if horse_link:

            horse_name = clean_text(
                horse_link.get_text()
            )

        else:

            horse_name = clean_text(
                cells[3].get_text()
            )

        if not horse_name:

            continue

        # 斤量
        weight = to_number(
            cells[5].get_text(strip=True)
        )

        # 騎手
        jockey_link = cells[6].find("a")

        if jockey_link:

            jockey = clean_text(
                jockey_link.get_text()
            )

        else:

            jockey = clean_text(
                cells[6].get_text()
            )

        if jockey in ["○○", "未定", "--", ""]:

            jockey = ""

        # 単勝オッズ
        odds_element = row.select_one(
            'span[id^="odds-1_"]'
        )

        if odds_element:

            odds = to_number(
                odds_element.get_text(strip=True)
            )

        else:

            odds = float("nan")

        records.append({

            "馬番": horse_number,

            "馬名": horse_name,

            "騎手": jockey,

            "斤量": weight,

            "単勝オッズ": odds

        })

    df = pd.DataFrame(

        records,

        columns=[
            "馬番",
            "馬名",
            "騎手",
            "斤量",
            "単勝オッズ"
        ]
    )

    if df.empty:

        raise ValueError(
            "出走馬情報を取得できませんでした。"
        )

    return df


# ==========================================
# 取得テスト
# ==========================================

if __name__ == "__main__":

    race_name = "ターコイズS"

    race_id = RACE_IDS[race_name]

    print("取得レース:", race_name)

    df = fetch_entries(race_id)

    print(df.to_string(index=False))

    print("\n取得頭数:", len(df))

    print(
        "馬番未確定:",
        df["馬番"].isna().sum()
    )

    print(
        "オッズ未取得:",
        df["単勝オッズ"].isna().sum()
    )