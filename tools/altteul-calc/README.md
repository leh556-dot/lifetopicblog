# 알뜰 계산소 (자체 수익 웹 허브 1호)

## v3 (2026-12-26) — 계산기 7종 · 결과 아래 맞춤 핫딜 1개

- 계산기 3종 추가: `calc/severance.html`(퇴직금), `calc/electricity.html`(전기요금 절약), `calc/impulse.html`(지름신 방어). 기존 4종과 합쳐 7종이 됐다. 2027년 기준(최저임금 10,700원 · 2027년 1분기 전기요금표)을 반영했다.
- **모든 계산기 결과 영역 바로 아래에 주제별 맞춤 핫딜 1개**가 붙는다(`.deal-match`). `build.py` 가 `data/deal_match.json` 의 주제별 키워드로 `data/deals.json` 상품을 점수 매겨 고르고(`DEALMATCH:START/END` 마커 안) 제휴 링크(`rel="sponsored nofollow noopener"`)로 렌더한다. 입력 전 패널보다 위, 결과(`.result-hero`/`.ps-kpis`) 바로 다음 자리에 온다.
  - 매칭 결과(2026-12-26): 실수령→삼성 충전케이블 · 경조사비→다향 오리고기 · 연차수당→휴앤바디 마사지스틱 · 점심값→쿠잉 계란찜기 · 퇴직금→샤오미 무선 이어폰 · 전기요금→K2 방한 귀마개 · 지름신→1+1 마사지볼(3,900원).
  - `data/deal_match.json` 의 `lead` 문구와 `keys` 만 고치고 `python build.py` 를 돌리면 다시 매칭된다.
- 지름신 방어 계산기는 결과 아래 맞춤 핫딜의 `data-price` 를 읽어 “같은 돈이면 그 상품 몇 개”를 함께 보여준다.
- 검증: `verify_web.py` — 432검사 fail 0 · console 0 · pageerror 0 · http 0 · requestfailed 0 · overflow 0 · external 0 (390·1280 + 320·430 폭). 새 계산기 계산값, 7종 내비·관련 계산기, 맞춤 핫딜 1개·제휴 고지·위치까지 확인한다.
- 320px 에서 점심값 페이지 fieldset 이 넘치던 문제를 `.field-group{min-width:0}` 로 고쳤다.

## v2 (2026-12-26)

- 디자인 토큰: 배경 #FAF8F5·카드 #FFFFFF·선 #E7E3DC·액션 #5B21B6·할인 #BE123C, 라운드 10/16/24, 그림자 1단계, 숫자는 tabular-nums (`assets/site.css`).
- 홈 핫딜 비교표(`#table-h`): 정가·할인가·할인율·아끼는 돈, 정렬 칩 4개(할인율·낮은 가격·많이 아끼는·정가 높은 순)와 행 전체 클릭(새 창)은 `assets/site.js`.
- CTA 밴드와 공용 푸터의 자매 사이트 링크(오늘의 핫딜 특가·라이프토픽·생활 꿀팁 & 정보통)를 9개 페이지에 같은 모양으로 넣었다.
- 계산기 3종(실수령·경조사비·연차수당)은 로직 그대로 색만 허브 팔레트(보라)로 통일했고, 푸터 위에 관련 계산기 스트립을 달았다.
- 입력 프리셋 칩: 실수령 시급 4개, 연차수당 통상임금 3개·남은 연차 4개(각 페이지 하단 별도 `<script>`).
- 점심값 계산기는 결과 강조 카드 → 입력(프리셋 칩) → 명세서형 행 → 스택 막대 순서로 다시 짰다. 기존 id·계산식은 그대로.
- 내부 링크는 전부 상대경로(홈 `index.html`, calc `../index.html`)라 서브패스 호스팅에서도 동작한다. canonical·og:url·JSON-LD 의 `https://raun-hub.pages.dev` 만 `--site-url` 로 바뀐다.
- `python build.py` 가 카드(`DEALS`)·JSON-LD 에 더해 비교표 행(`DEALSTABLE`)도 채운다. 정렬은 할인율 ↓ → 아끼는 돈 ↓ → 이름 ↑, 두 번 돌려도 결과가 같다.

정적 사이트입니다. Cloudflare Pages 에 폴더째 올리면 바로 동작합니다. 기본 주소는 `https://raun-hub.pages.dev` 입니다.

**지금은 배포하지 않았습니다. 라운 님 승인 후 배포합니다.**

## 1. 로컬 미리보기

```
python -m http.server 8000
```

브라우저에서 http://localhost:8000 을 엽니다. 로컬에서는 광고 스크립트가 로드되지 않고 광고 슬롯은 빈 영역(높이 110px)으로 남습니다.

## 2. 자동 검증

```
python verify_web.py
```

Python 3.13 과 playwright 가 필요합니다. 폴더를 임의 포트로 서빙하고 9개 페이지를 모바일 390×844·데스크톱 1280×900 으로 엽니다. 확인 항목은 console error, pageerror, HTTP 400 이상, requestfailed, 가로 오버플로(320·430 폭 포함), JSON-LD 파싱·필수 `@type`, 점심값 계산(12000원×20일 = 240,000원), 실수령액 입력 반응, 홈의 카드 10개·광고 슬롯 2개 이상·광고 스크립트 0개입니다.

- 결과는 `verify_report.json`, 스크린샷은 `screenshots/` 에 저장됩니다.
- 실패가 0이면 exit 0, 아니면 exit 1.
- 상품 이미지처럼 다른 호스트(pstatic.net)의 로드 실패는 실패로 세지 않고 `external_issues` 에 따로 적습니다. 이 사이트 파일의 문제만 실패입니다.

## 3. 도메인 바꾸기

```
python build.py --site-url https://새주소
```

모든 `.html`, `robots.txt`, `sitemap.xml` 안의 주소를 바꿉니다. `data/deals.json` 을 고쳤을 때는 `python build.py` 만 돌리면 `index.html` 의 카드와 ItemList JSON-LD 가 다시 만들어집니다. 같은 입력이면 결과가 같습니다.

## 4. Cloudflare Pages 배포 (승인 후)

- 대시보드 Direct Upload: 이 폴더를 zip 으로 올립니다. 프로젝트 이름을 `raun-hub` 로 하면 주소가 https://raun-hub.pages.dev 가 됩니다.
- 또는 명령줄: `npx wrangler pages deploy . --project-name raun-hub`

올리기 전에 `seed/`, `screenshots/`, `verify_report.json`, `verify_web.py`, `build.py` 는 빼도 됩니다(사이트 동작과 무관).

## 5. AdSense

1. AdSense 콘솔 > 사이트 > `raun-hub.pages.dev` 를 추가합니다.
2. 자동 광고를 켜면 `assets/ads.js` 가 운영(https) 주소에서만 광고 스크립트를 로드합니다.
3. 수동 슬롯을 쓰려면 `assets/ads.js` 의 `CFG.slots` 에 `top`·`mid`·`bottom` 광고 단위 ID 를 채웁니다. 비워 두면 자동 광고만 씁니다.
4. `ads.txt` 는 이미 들어 있습니다. 승인 전에는 광고가 비어 보일 수 있습니다.

## 6. 파일 목록

| 파일 | 설명 |
|---|---|
| `index.html` | 허브 홈. 계산기 7종 목록, 핫딜 비교 카드 10개 |
| `calc/salary.html` | 실수령액 계산기(시드 그대로 + 허브 헤더·푸터·광고) |
| `calc/gift.html` | 경조사비 계산기(경조사 장부는 localStorage) |
| `calc/annual.html` | 연차수당 계산기 |
| `calc/lunch.html` | 한 달 점심값 계산기(신규) |
| `calc/severance.html` | 퇴직금 계산기(2027년 기준, 상여금·연차수당 합산) |
| `calc/electricity.html` | 전기요금 절약 계산기(2027년 1분기 요금표, 누진 3단계·슈퍼유저) |
| `calc/impulse.html` | 지름신 방어 계산기(일한 시간, 방어 점수, 72시간 규칙) |
| `about.html` `privacy.html` `contact.html` `404.html` | 소개·개인정보처리방침·문의·없는 페이지 |
| `assets/site.css` | 허브 공용 스타일(`site-` 접두사) |
| `assets/site.js` | 헤더 현재 페이지 표시 |
| `assets/ads.js` | AdSense 로더(로컬에서는 아무것도 안 함) |
| `data/deals.json` | 핫딜 상품 10종 |
| `data/deal_match.json` | 계산기별 맞춤 핫딜 매칭 규칙(lead·keys) |
| `build.py` | 상품 카드·JSON-LD·맞춤 핫딜 1개 주입, 도메인 치환 |
| `verify_web.py` | Playwright 자동 검증 |
| `UI10_CHECKLIST.md` | UI 10계명 점검표 |
| `robots.txt` `sitemap.xml` `ads.txt` `_headers` `_redirects` | 검색·광고·Cloudflare 설정 |
| `seed/` | 원본 시드(읽기 전용, 배포 불필요) |

## 알아 둘 점

- Cloudflare Pages 는 `/about.html` 요청을 `/about` 으로 리다이렉트합니다. canonical·sitemap 은 지시대로 `.html` 주소를 쓰므로, 배포 후 Search Console 에서 색인 주소를 확인하세요.
- 핫딜 가격은 `data/deals.json` 의 `checked` 시점 값입니다. 갱신하려면 JSON 을 고치고 `python build.py` 를 돌립니다.
