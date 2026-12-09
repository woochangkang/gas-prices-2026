# 미국 유가 트래커 (gas-prices-2026)

미국 휘발유·디젤 소매가. EIA 주간 조사(전국·PADD 권역 9곳·주 9곳·도시 10곳, 보통·중급·고급·디젤)가 주 자료이고, 50개 주 지도는 EIA 주 값이 없는 주에 소속 PADD 권역 값을 대입해 표시한다. 2026 중간선거 경합주(Cook 상원·주지사 Toss-up/Lean) 표시. AAA 일일 주별 평균(2026-10-12~12-04)은 과거 자료로 보존.

- 사이트: https://woochangkang.github.io/gas-prices-2026/
- 갱신: `.github/workflows/update.yml` — 매주 화요일 08:17 KST(월 23:17 UTC) + 예비 수요일 08:17 KST (EIA 엑셀 재다운로드, Cook 등급) → `data/` 커밋 → Pages 배포
- 2026-12-09 전환: AAA가 2026-12-05부터 Cloudflare 봇 확인으로 자동 접속을 모두 막아(Actions·로컬 모두 403, robots.txt까지) AAA 수집 단계를 워크플로에서 뺐다. `fetch_aaa.py`는 남겨 두되 돌리지 않는다. 우회 수집(헤드리스 브라우저·대행 서비스·비공식 API)은 하지 않는다(교수님 결정).

## 파이프라인
| 스크립트 | 산출 | 비고 |
|---|---|---|
| `scripts/fetch_aaa.py [--refs]` | `data/aaa_daily.csv`, `data/aaa_refs.csv` | **2026-12-04 이후 중단(워크플로에서 제외)**. 기존 CSV는 과거 자료 |
| `scripts/fetch_eia.py` | `data/eia_weekly.json` | pswrgvwall.xls(Data 3·6·9 = Regular·Midgrade·Premium All Formulations) · psw18vwall.xls(Data 1 No 2 Diesel) + dnav `EMM_EPM{R,M,P}_PTE_R5XCA_DPGw.xls`(서부 해안 캘리포니아 제외), 키 불필요 |
| `scripts/fetch_ratings.py` | `data/ratings.json` | 270toWin 게재 Cook 상원·주지사. as_of=「As of」(Cook 기준일), posted_at=270toWin 게시 |
| `scripts/build.py` | `data/site.json`, `status.json` | 51곳 × 4종 = EIA 주 값 또는 PADD 대입(`src`: state/padd, `area`), 권역·도시 표, AAA 과거 이력. status.json = EIA 최신 조사일, late_after_days 10 |

정적 페이지: `index.html`(개요·타일 지도·주별 표·권역/도시 표), `trends.html`(EIA 장기·지역·AAA 일일 과거 자료), `about.html`(출처·방법). 로컬 확인: `python3 -m http.server`.

## 확인된 데이터 사실 (2026-10-12)
- EIA 휘발유 주 단위 = CA·CO·FL·MA·MN·NY·OH·TX·WA 9곳뿐, 디젤 주 단위 = CA뿐(도시 디젤도 없음, dnav 시계열 404 — 2026-12-09 확인). 나머지는 PADD 대입.
- AAA는 과거 일별 주 평균 아카이브 없음(추정) → 일일 기록은 2026-10-12부터. 그 이전은 주별 페이지의 어제·1주·1달·1년 전 값.
- AAA는 기본 curl UA에 403, 브라우저 UA로는 200이었으나 2026-12-05부터는 브라우저 UA도 403(Cloudflare 봇 확인).
