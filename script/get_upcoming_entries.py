
import re
import requests
import pandas as pd

from bs4 import BeautifulSoup
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

OUTPUT_PATH = DATA_DIR / "upcoming_entries.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

RACES = [
    {
        "開催日": "2026-12-19",
        "レース名": "ターコイズS",
        "正式名称": "ターコイズステークス",
        "競馬場": "中山",
        "URL": (
            "https://jra.jp/JRADB/accessD.html"
            "?CNAME=pw01dde0106202605051120261219%2F9A"
        )
    }
]


def get_entries(race):

    print(f"\n===== {race['レース名']} 取得開始 =====")

    response = requests.get(
        race["URL"],
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    response.encoding = response.apparent_encoding

    soup = BeautifulSoup(response.text, "html.parser")

    page_text = soup.get_text(" ", strip=True)

    if race["正式名称"] not in page_text:
        raise RuntimeError("対象レースが一致しません")

    target_table = None

    for table in soup.find_all("table"):

        header = table.find("tr")

        if header is None:
            continue

        text = header.get_text(" ", strip=True)

        if all(
            word in text
            for word in ["馬番", "馬名", "騎手"]
        ):
            target_table = table
            break

    if target_table is None:
        raise RuntimeError("出馬表が見つかりません")

    entries = []

    for row in target_table.find_all("tr"):

        cells = row.find_all("td", recursive=False)

        if len(cells) < 4:
            continue

        horse_number = cells[1].get_text(strip=True)

        if not horse_number.isdigit():
            continue

        # 枠番
        frame = cells[0].get_text(strip=True)

        if not frame:
            img = cells[0].find("img")
            if img:
                frame = img.get("alt", "")

        frame_match = re.search(r"[1-8]", frame)

        frame_number = (
            int(frame_match.group())
            if frame_match else None
        )

        # 馬名
        horse_text = cells[2].get_text(" ", strip=True)

        horse_match = re.match(
            r"^(.+?)\s*\(\d+\.\d+\.\d+\.\d+\)",
            horse_text
        )

        if not horse_match:
            raise RuntimeError(
                f"馬名を抽出できません: 馬番{horse_number}"
            )

        horse_name = horse_match.group(1).strip()

        # 性齢・斤量・騎手
        jockey_text = cells[3].get_text(" ", strip=True)

        sex_age_match = re.search(
            r"[牡牝せセ]\d+",
            jockey_text
        )

        weight_match = re.search(
            r"(\d+(?:\.\d+)?)\s*kg",
            jockey_text
        )

        sex_age = (
            sex_age_match.group()
            if sex_age_match else ""
        )

        weight = (
            float(weight_match.group(1))
            if weight_match else None
        )

        jockey = (
            jockey_text[weight_match.end():].strip()
            if weight_match else ""
        )

        entries.append({
            "開催日": race["開催日"],
            "レース名": race["レース名"],
            "競馬場": race["競馬場"],
            "枠番": frame_number,
            "馬番": int(horse_number),
            "馬名": horse_name,
            "性齢": sex_age,
            "斤量": weight,
            "騎手": jockey,
            "出走ステータス": "出馬表掲載",
            "情報取得日時": datetime.now(
                ZoneInfo("Asia/Tokyo")
            ).isoformat(timespec="seconds"),
            "出典URL": race["URL"]
        })

    df = pd.DataFrame(entries)

    if df.empty:
        raise RuntimeError("出走馬を取得できませんでした")

    if df["馬番"].duplicated().any():
        raise RuntimeError("馬番が重複しています")

    df = df.sort_values("馬番")

    print(
        df[
            ["枠番", "馬番", "馬名", "性齢", "斤量", "騎手"]
        ].to_string(index=False)
    )

    print(f"\n取得頭数: {len(df)}頭")

    return df


if __name__ == "__main__":

    results = []

    for race in RACES:

        try:
            results.append(get_entries(race))

        except Exception as e:
            print(f"取得失敗: {e}")

    if results:

        new_df = pd.concat(results, ignore_index=True)

        if OUTPUT_PATH.exists():

            old_df = pd.read_csv(
                OUTPUT_PATH,
                encoding="utf-8-sig"
            )

            keys = ["開催日", "レース名", "競馬場"]

            updated_races = new_df[keys].drop_duplicates()

            old_df = old_df.merge(
                updated_races,
                on=keys,
                how="left",
                indicator=True
            )

            old_df = old_df[
                old_df["_merge"] == "left_only"
            ].drop(columns="_merge")

            new_df = pd.concat(
                [old_df, new_df],
                ignore_index=True
            )

        new_df = new_df.sort_values(
            ["開催日", "レース名", "馬番"]
        )

        new_df.to_csv(
            OUTPUT_PATH,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"\n合計保存頭数: {len(new_df)}頭")
        print(f"保存先: {OUTPUT_PATH}")
        print("CSV保存完了！")

    else:
        print("取得できたデータはありません")
