
import re
import unicodedata
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from bs4 import BeautifulSoup


YEARS = [2026, 2027]

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

today = datetime.now(ZoneInfo("Asia/Tokyo")).date()

WEEKDAYS = ["月", "火", "水", "木", "金", "土", "日"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; UniversityResearch/1.0)"
}

COLUMNS = [
    "開催日",
    "レース名",
    "グレード",
    "競馬場",
    "距離(m)",
    "コース",
    "出走条件",
    "曜日",
    "出典"
]


def get_upcoming_races(year):

    url = (
        "https://www.jra.go.jp/datafile/seiseki/"
        f"replay/{year}/jyusyo.html"
    )

    print(f"\n===== {year}年の重賞レース取得開始 =====")

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    response.encoding = response.apparent_encoding

    soup = BeautifulSoup(response.text, "html.parser")

    # 年度の確認
    title = soup.title.get_text(strip=True) if soup.title else ""

    if str(year) not in title:
        raise RuntimeError(f"取得先の年度が一致しません: {title}")

    # 重賞一覧テーブルを探す
    target_table = None

    for table in soup.find_all("table"):

        text = table.get_text(" ", strip=True)

        if (
            "レース名" in text
            and "競馬場" in text
            and "コース" in text
        ):
            target_table = table
            break

    if target_table is None:
        raise RuntimeError("重賞一覧テーブルが見つかりません")

    races = []
    parsed_count = 0

    for tr in target_table.find_all("tr"):

        cells = [
            cell.get_text(" ", strip=True)
            for cell in tr.find_all(
                ["th", "td"],
                recursive=False
            )
        ]

        if len(cells) < 5:
            continue

        date_text, race_text, venue, condition, course = cells[:5]

        date_text = unicodedata.normalize("NFKC", date_text)
        course = unicodedata.normalize("NFKC", course)

        # 開催日の取得
        date_match = re.search(
            r"(\d+)月\s*(\d+)日",
            date_text
        )

        if not date_match:
            continue

        month = int(date_match.group(1))
        day = int(date_match.group(2))

        race_date = datetime(year, month, day).date()

        weekday = WEEKDAYS[race_date.weekday()]

        # JRA掲載の曜日と照合
        weekday_match = re.search(
            r"\(([月火水木金土日])",
            date_text
        )

        if weekday_match:
            official_weekday = weekday_match.group(1)

            if official_weekday != weekday:
                raise RuntimeError(
                    f"曜日不一致: {year}年{date_text}"
                )

        # グレードの取得
        normalized = unicodedata.normalize(
            "NFKC", race_text
        )

        normalized = normalized.strip()

        grade_match = re.match(
            r"^(J\s*[・.]?\s*)?G\s*(III|II|I|3|2|1)(?![I0-9])",
            normalized,
            flags=re.IGNORECASE
        )

        if grade_match:

            grade_number = grade_match.group(2).upper()

            grade_number = {
                "I": "1",
                "II": "2",
                "III": "3"
            }.get(grade_number, grade_number)

            prefix = "J・G" if grade_match.group(1) else "G"

            grade = prefix + grade_number

            race_name = normalized[
                grade_match.end():
            ].strip()

        else:
            # 格付け申請中なども残す
            grade = "未確定"
            race_name = normalized

        # 距離の取得
        distance_match = re.search(
            r"([\d,]+)\s*(?:メートル|m)",
            course
        )

        distance = (
            int(distance_match.group(1).replace(",", ""))
            if distance_match else None
        )

        # コースの判定
        if grade.startswith("J・G") or "障" in course:
            surface = "障害"
        elif "芝" in course:
            surface = "芝"
        elif "ダ" in course:
            surface = "ダート"
        else:
            surface = "不明"

        parsed_count += 1

        # 終了したレースを除外
        if race_date < today:
            continue

        races.append({
            "開催日": race_date.isoformat(),
            "レース名": race_name,
            "グレード": grade,
            "競馬場": venue,
            "距離(m)": distance,
            "コース": surface,
            "出走条件": condition,
            "曜日": weekday,
            "出典": url
        })

    if parsed_count == 0:
        raise RuntimeError("レース情報を取得できませんでした")

    df = pd.DataFrame(races, columns=COLUMNS)

    df = df.drop_duplicates()

    df = df.sort_values(
        ["開催日", "競馬場"]
    ).reset_index(drop=True)

    # CSVの保存
    output_path = (
        DATA_DIR / f"jra_{year}_upcoming_grades.csv"
    )

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(df.to_string(index=False))

    print(f"\n年間取得件数: {parsed_count}件")
    print(f"開催予定レース: {len(df)}件")

    print("\nグレード別件数")
    print(df["グレード"].value_counts())

    print(f"\n保存先: {output_path}")
    print("CSV保存完了！")

    return df


if __name__ == "__main__":

    for year in YEARS:

        try:
            get_upcoming_races(year)

        except Exception as e:
            print(f"{year}年の取得に失敗しました: {e}")
