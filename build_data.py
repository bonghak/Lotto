#!/usr/bin/env python3
"""한국 로또 6/45 당첨번호 데이터 수집·검증·반영 도구.

결과: data/lotto_10y.json 저장 + www/app.js 안의 RAW_DRAWS 블록 교체

기본 사용: python build_data.py
로컬 원본 사용: python build_data.py --src all.json
기간 변경: python build_data.py --years 5

공개 GitHub 데이터는 편의를 위한 미러입니다. 배포 전 동행복권 공식 결과와
최신 회차 및 표본 회차를 별도로 대조하는 것을 권장합니다.
"""
from __future__ import annotations
import argparse, json, re, sys, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

SRC_URL = "https://raw.githubusercontent.com/smok95/lotto/main/results/all.json"
HERE = Path(__file__).resolve().parent
APP_JS = HERE / "www" / "app.js"          # 데이터가 들어 있는 파일 (RAW_DRAWS)
OUT_JSON = HERE / "data" / "lotto_10y.json"

def load_rows(src: str | None) -> list[dict]:
    if src:
        payload = json.loads(Path(src).read_text(encoding="utf-8"))
    else:
        print("다운로드 중:", SRC_URL)
        req = urllib.request.Request(SRC_URL, headers={"User-Agent": "Lotto645-data-builder/2.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list) or not payload:
        raise ValueError("원본 데이터는 비어 있지 않은 JSON 배열이어야 합니다.")
    return payload

def validate(rows: list[dict]) -> None:
    """모든 원본 회차의 필드, 번호, 날짜, 연속성을 검증한다."""
    previous_no = None
    previous_date = None
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("회차 데이터가 객체 형식이 아닙니다.")
        no, draw_date = row.get("draw_no"), row.get("date")
        numbers, bonus = row.get("numbers"), row.get("bonus_no")
        if type(no) is not int or no < 1:
            raise ValueError(f"잘못된 회차 번호: {no!r}")
        if not isinstance(draw_date, str):
            raise ValueError(f"{no}회 날짜가 문자열이 아닙니다.")
        try:
            parsed = date.fromisoformat(draw_date[:10])
        except ValueError as exc:
            raise ValueError(f"{no}회 날짜 형식 오류: {draw_date!r}") from exc
        if parsed.weekday() != 5:
            raise ValueError(f"{no}회 추첨일이 토요일이 아닙니다: {parsed}")
        if not isinstance(numbers, list) or len(numbers) != 6 or any(type(x) is not int or not 1 <= x <= 45 for x in numbers):
            raise ValueError(f"{no}회 본번호는 1~45 정수 6개여야 합니다.")
        if len(set(numbers)) != 6:
            raise ValueError(f"{no}회 본번호가 중복됩니다.")
        if numbers != sorted(numbers):
            raise ValueError(f"{no}회 본번호가 오름차순이 아닙니다.")
        if type(bonus) is not int or not 1 <= bonus <= 45 or bonus in numbers:
            raise ValueError(f"{no}회 보너스 번호가 올바르지 않습니다.")
        if previous_no is not None:
            if no != previous_no + 1:
                raise ValueError(f"회차 누락 또는 중복: {previous_no} -> {no}")
            if parsed - previous_date != timedelta(days=7):
                raise ValueError(f"{no}회 추첨일 간격이 7일이 아닙니다.")
        previous_no, previous_date = no, parsed

def years_ago(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return (day - timedelta(days=1)).replace(year=day.year - years)

def atomic_write(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)

def main() -> int:
    parser = argparse.ArgumentParser(description="로또 6/45 당첨 데이터 검증 및 HTML 반영")
    parser.add_argument("--years", type=int, default=10, help="분석 기간(년, 기본 10)")
    parser.add_argument("--src", help="로컬 원본 all.json 경로(생략하면 공개 저장소에서 다운로드)")
    args = parser.parse_args()
    if not 1 <= args.years <= 30:
        parser.error("--years는 1~30 사이여야 합니다.")
    try:
        rows = load_rows(args.src)
        if any(not isinstance(item, dict) for item in rows):
            raise ValueError("원본의 각 회차는 JSON 객체여야 합니다.")
        rows.sort(key=lambda item: item.get("draw_no", -1))
        validate(rows)
        latest = date.fromisoformat(rows[-1]["date"][:10])
        cutoff = years_ago(latest, args.years)
        picked = [row for row in rows if date.fromisoformat(row["date"][:10]) > cutoff]
        if not picked:
            raise ValueError("선택한 기간에 해당하는 회차가 없습니다.")
        compact = [[r["draw_no"], r["date"][:10], *r["numbers"], r["bonus_no"]] for r in picked]
        OUT_JSON.parent.mkdir(exist_ok=True)
        atomic_write(OUT_JSON, json.dumps(compact, ensure_ascii=False, indent=2) + "\n")
        if not APP_JS.exists():
            raise ValueError(f"데이터를 넣을 파일이 없습니다: {APP_JS}")
        text = APP_JS.read_text(encoding="utf-8")
        body = ",\n".join(json.dumps(row, ensure_ascii=False) for row in compact)
        block = f"/*DATA_START*/\nconst RAW_DRAWS = [\n{body}\n];\n/*DATA_END*/"
        updated, count = re.subn(r"/\*DATA_START\*/.*?/\*DATA_END\*/", lambda _: block, text, count=1, flags=re.S)
        if count != 1:
            raise ValueError("app.js의 DATA_START/DATA_END 데이터 영역을 정확히 하나 찾지 못했습니다.")
        atomic_write(APP_JS, updated)
        print(f"검증 완료: {picked[0]['draw_no']}회({compact[0][1]}) ~ {picked[-1]['draw_no']}회({compact[-1][1]}), 총 {len(picked)}회")
        print("JSON:", OUT_JSON)
        print("앱 데이터 갱신:", APP_JS)
        print("주의: 공개 미러 데이터이므로 공식 동행복권 결과와 별도 대조하세요.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
