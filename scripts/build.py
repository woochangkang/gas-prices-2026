#!/usr/bin/env python3
"""수집 결과를 사이트용 data/site.json 으로 합친다(개요·주별 표가 읽음).

- EIA 주간(주 자료, 2026-12-09 전환): 51곳 × 연료 4종의 최신 주 값과 1주·1년(52주) 변화.
  EIA가 주 값을 내는 곳(휘발유 9개 주, 디젤은 CA뿐)은 그 값을, 나머지는 소속 PADD 권역 값을 대입하고
  source="padd"로 표시한다. PADD 1은 하위 권역(1A·1B·1C), PADD 5의 CA 외 주는 「서부 해안(캘리포니아 제외)」을 쓴다.
- AAA 일일: 2026-12-04에서 중단(출처가 자동 수집을 차단). 기존 기록을 과거 자료로만 싣는다.
- 경합 표시: fetch_ratings.py가 270toWin에서 받은 Cook Political Report 상원·주지사 등급(data/ratings.json)
  경합 = Toss-up 또는 Lean(양당). as_of = Cook 기준일, posted_at = 270toWin 게시 시각, fetched_at = 수집 시각.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

ROOT = os.path.join(os.path.dirname(__file__), "..")
D = lambda *p: os.path.join(ROOT, "data", *p)  # noqa: E731
COMPETITIVE = {"Toss-up", "Lean D", "Lean R"}
FUELS = ["regular", "mid_grade", "premium", "diesel"]
NAMES = {
    "AK": "알래스카", "AL": "앨라배마", "AR": "아칸소", "AZ": "애리조나", "CA": "캘리포니아", "CO": "콜로라도",
    "CT": "코네티컷", "DC": "워싱턴 D.C.", "DE": "델라웨어", "FL": "플로리다", "GA": "조지아", "HI": "하와이",
    "IA": "아이오와", "ID": "아이다호", "IL": "일리노이", "IN": "인디애나", "KS": "캔자스", "KY": "켄터키",
    "LA": "루이지애나", "MA": "매사추세츠", "MD": "메릴랜드", "ME": "메인", "MI": "미시간", "MN": "미네소타",
    "MO": "미주리", "MS": "미시시피", "MT": "몬태나", "NC": "노스캐롤라이나", "ND": "노스다코타", "NE": "네브래스카",
    "NH": "뉴햄프셔", "NJ": "뉴저지", "NM": "뉴멕시코", "NV": "네바다", "NY": "뉴욕", "OH": "오하이오",
    "OK": "오클라호마", "OR": "오리건", "PA": "펜실베이니아", "RI": "로드아일랜드", "SC": "사우스캐롤라이나",
    "SD": "사우스다코타", "TN": "테네시", "TX": "텍사스", "UT": "유타", "VA": "버지니아", "VT": "버몬트",
    "WA": "워싱턴주", "WI": "위스콘신", "WV": "웨스트버지니아", "WY": "와이오밍",
}

# EIA PADD 소속(EIA 정의). 값은 이 주에 대입할 EIA 지역 코드.
PADD = {
    **dict.fromkeys(["CT", "ME", "MA", "NH", "RI", "VT"], "R1X"),
    **dict.fromkeys(["DE", "DC", "MD", "NJ", "NY", "PA"], "R1Y"),
    **dict.fromkeys(["FL", "GA", "NC", "SC", "VA", "WV"], "R1Z"),
    **dict.fromkeys(["IL", "IN", "IA", "KS", "KY", "MI", "MN", "MO", "NE", "ND", "SD", "OH", "OK", "TN", "WI"], "R20"),
    **dict.fromkeys(["AL", "AR", "LA", "MS", "NM", "TX"], "R30"),
    **dict.fromkeys(["CO", "ID", "MT", "UT", "WY"], "R40"),
    **dict.fromkeys(["AK", "AZ", "HI", "NV", "OR", "WA"], "R5XCA"), "CA": "R50",
}
AAA_STOP = "2026-12-04"


def num(s: str):
    return round(float(s), 3) if s not in ("", None) else None


def read_csv(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ratings() -> dict:
    path = D("ratings.json")
    if not os.path.exists(path):
        print("[warn] data/ratings.json 없음 — 경합 표시 없이 빌드", file=sys.stderr)
        return {}
    feed = json.load(open(path, encoding="utf-8"))
    return {race: {"label": feed["label"], "fetched_at": feed["fetched_at"], **r} for race, r in feed["races"].items()}


def eia_point(p: dict, area: str) -> dict | None:
    v = p["series"].get(area)
    if not v or v[-1] is None:
        return None
    pick = lambda k: v[-1 - k] if len(v) > k and v[-1 - k] is not None else None  # noqa: E731
    w, y = pick(1), pick(52)
    return {"v": v[-1], "w": None if w is None else round(v[-1] - w, 3), "y": None if y is None else round(v[-1] - y, 3)}


def main() -> int:
    eia = json.load(open(D("eia_weekly.json"), encoding="utf-8"))
    P = eia["products"]
    week = P["regular"]["weeks"][-1]
    for f in FUELS:
        if P[f]["weeks"][-1] != week:
            print(f"[warn] {f} 최신 주 {P[f]['weeks'][-1]} ≠ 일반 휘발유 {week}", file=sys.stderr)

    rt = ratings()
    states = []
    for st in sorted(NAMES):
        races = []
        for race, src in rt.items():
            lab = src["ratings"].get(st)
            for one in (lab if isinstance(lab, list) else [lab] if lab else []):
                races.append({"race": race, "rating": one, "competitive": one in COMPETITIVE})
        price = {}
        for f in FUELS:
            own = eia_point(P[f], "S" + st)
            area = "S" + st if own else PADD[st]
            pt = own or eia_point(P[f], area)
            price[f] = {**pt, "src": "state" if own else "padd", "area": area} if pt else None
        states.append({"code": st, "name": NAMES[st], "padd": PADD[st], "price": price, "races": races,
                       "competitive": any(x["competitive"] for x in races)})

    # 권역·도시 표: 전국·PADD·도시(주 9곳은 주별 표에 이미 있음)
    areas = [a for a in eia["areas"] if not a.startswith("S")]
    regions = [{"code": a, "name": eia["areas"][a], "price": {f: eia_point(P[f], a) for f in FUELS}} for a in areas]

    # AAA 과거 자료(2026-12-04에서 중단)
    daily = read_csv(D("aaa_daily.csv"))
    aaa = None
    if daily:
        last = max(r["date"] for r in daily)
        history = defaultdict(lambda: {"dates": [], **{f: [] for f in FUELS}})
        for r in sorted(daily, key=lambda r: r["date"]):
            h = history[r["state"]]
            h["dates"].append(r["date"])
            for f in FUELS:
                h[f].append(num(r[f]))
        refs = defaultdict(dict)
        for r in read_csv(D("aaa_refs.csv")):
            if r["date"] == last:
                refs[r["state"]][r["period"]] = {f: num(r[f]) for f in FUELS}
        aaa = {"first_date": min(r["date"] for r in daily), "last_date": last, "stopped": AAA_STOP,
               "history": history, "refs": refs}

    site = {"built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "eia_week": week,
            "eia_fetched_at": eia["fetched_at"], "area_names": eia["areas"], "states": states, "regions": regions, "aaa": aaa,
            "ratings_meta": {k: {x: v[x] for x in ("label", "as_of", "posted_at", "detail_url", "fetched_at")} for k, v in rt.items()}}
    with open(D("site.json"), "w", encoding="utf-8") as f:
        json.dump(site, f, ensure_ascii=False, separators=(",", ":"))
    # 허브(us-elections-2026.github.io/hub.html)가 읽는 자료 기준일. EIA는 매주 월요일 조사·대개 월요일 오후(미 동부) 발표,
    # 연휴 주에는 하루 늦으므로 조사일 + 10일이 지나면 지연으로 본다.
    with open(os.path.join(ROOT, "status.json"), "w", encoding="utf-8") as f:
        json.dump({"data_as_of": week, "basis": "EIA 주간 조사일(월)", "late_after_days": 10,
                   "generated_at": site["built_at"]}, f, ensure_ascii=False, indent=1)
    n_own = {f: sum(1 for s in states if s["price"][f] and s["price"][f]["src"] == "state") for f in FUELS}
    print(f"site.json: EIA {week} 51곳(주 자체 값 {n_own}, 나머지 PADD 대입), 권역·도시 {len(regions)}, "
          f"경합 {sum(s['competitive'] for s in states)}곳, 등급 {list(rt)}, AAA 과거 {aaa and aaa['last_date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
