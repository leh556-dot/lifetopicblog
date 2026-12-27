# 실무 무료 웹툴 8종 (`lifetopicblog.com/tools/`)

2026-12-27에 만든 서버비 0원 정적 웹툴 모음. 모든 처리는 브라우저 안에서만 하며 파일·입력값을 서버로 보내지 않는다.
배포는 GitHub Pages(`leh556-dot/lifetopicblog` 저장소 `main` 브랜치 → `lifetopicblog.com`).

## 라이브 URL

| 도구 | URL | 폴더 |
| --- | --- | --- |
| 통합 허브 | https://lifetopicblog.com/tools/ | `tools/index.html` |
| PDF 합치기·페이지 나누기 | https://lifetopicblog.com/tools/pdf-merge/ | `tools/pdf-merge/index.html` |
| 이미지 용량 압축·리사이즈·포맷 변환 | https://lifetopicblog.com/tools/image-compress/ | `tools/image-compress/index.html` |
| 유튜브·릴스·쇼츠 안전영역 체커 | https://lifetopicblog.com/tools/safe-zone/ | `tools/safe-zone/index.html` |
| 자막(.srt·.vtt·.txt) 변환·싱크 조절기 | https://lifetopicblog.com/tools/subtitle-sync/ | `tools/subtitle-sync/index.html` |
| 글자수·공백·바이트·해시태그 카운터 | https://lifetopicblog.com/tools/text-counter/ | `tools/text-counter/index.html` |
| QR코드 즉시 생성기 | https://lifetopicblog.com/tools/qr-code/ | `tools/qr-code/index.html` |
| 유튜브 썸네일 추출·화질 비교기 | https://lifetopicblog.com/tools/youtube-thumb/ | `tools/youtube-thumb/index.html` |
| 단위당 가격·1+1 가성비 비교 계산기 | https://lifetopicblog.com/tools/unit-price/ | `tools/unit-price/index.html` |

기존 생활 계산기(같은 `/tools/` 아래, 허브에서 서로 링크):

- 알뜰 계산소 https://lifetopicblog.com/tools/altteul-calc/ (`tools/altteul-calc/`, 자체 `assets/site.css`·`verify_web.py` 보유)
- 최저임금 실수령 계산기 https://lifetopicblog.com/tools/wage-calc/
- 고속도로 미납 부가통행료 계산기 https://lifetopicblog.com/tools/highway-toll-calc/

## 폴더 구조

```
tools/
├── index.html                 허브 (CollectionPage·ItemList·FAQPage JSON-LD)
├── README.md                  이 문서
├── assets/
│   ├── webtools.css           공용 스타일 (알뜰 계산소 site.css 기반 + 웹툴 컴포넌트, 2026-12-27 추가분은 하단)
│   ├── webtools.js            공용 도우미 (WT: $, fmtBytes, fmtWon, downloadBlob, copyText, toast, debounce…) + 헤더 aria-current
│   ├── ads.js                 AdSense 로더 (ca-pub-5182505633880278, https에서만 로드)
│   └── favicon.svg
├── vendor/
│   ├── pdf-lib.min.js         pdf-lib 1.17.1 (MIT) — PDF 합치기·나누기
│   ├── qrcode.min.js          qrcode-generator 1.4.4 (MIT) — QR 생성
│   └── NOTICE.txt             서드파티 고지
├── pdf-merge/index.html
├── image-compress/index.html
├── safe-zone/index.html
├── subtitle-sync/index.html
├── text-counter/index.html
├── qr-code/index.html
├── youtube-thumb/index.html
├── unit-price/index.html
├── altteul-calc/ · wage-calc/ · highway-toll-calc/   (기존)
```

각 툴 페이지는 **HTML 한 파일 + 인라인 스크립트**로 끝난다(빌드 단계 없음). 외부 CDN을 쓰지 않고 `vendor/`에 넣은
라이브러리를 불러오므로 오프라인·차단 환경에서도 동작한다. `vendor` 파일 끝의 `sourceMappingURL` 주석은 404를 막으려고 지웠다.

## 도구별 동작 메모

1. **pdf-merge** — `PDFLib.PDFDocument.load` → `copyPages` → `save()` → Blob → `<a download>`.
   - 합치기: 파일 여러 개, ↑/↓로 순서 변경, 2개 이상일 때만 버튼 활성.
   - 나누기: `1-3, 5` 형식 범위 파싱(1 기반, 표지는 1쪽). "하나로" 또는 "범위마다 따로" 저장.
   - 암호 걸린 PDF는 `load`가 throw → 토스트로 안내.
2. **image-compress** — `Image` → `canvas` → `toBlob(mime, quality)`. 최대 너비 프리셋(0/1920/1280/1080/800/640), 품질 10~100(5 간격).
   - JPG로 바꿀 때 투명 영역은 흰색으로 채운다. GIF 등 기타 형식이 "원본 유지"면 PNG로 저장.
3. **safe-zone** — 1080×1920 캔버스에 미디어를 contain으로 그리고 SVG 오버레이(`#szOverlay`)를 위에 겹친다.
   - 플랫폼 정의는 스크립트 상단 `PLATFORMS` 객체(shorts/reels/tiktok, % 좌표 → px = round(pct×1080/100)). **참고용 비율**이며 화면 문구에도 그렇게 적혀 있다.
   - 영상은 `<video>`를 숨은 요소로 두고 `currentTime`으로 프레임을 이동해 캔버스에 그린다.
   - "합성 이미지 PNG 저장"은 오프스크린 캔버스에 같은 도형을 다시 그려 `toBlob` → 다운로드.
4. **subtitle-sync** — `parseCues()`가 SRT/VTT를 자동 판별(타임코드 `,`/`.` 모두 허용, VTT의 `MM:SS.mmm`도 허용).
   - 타임코드가 없으면 TXT로 보고 한 줄 2.5초 간격으로 시간을 붙인다.
   - 오프셋(초, −600~600)은 ms 단위로 더하고, 0초 이전은 0으로 자르며 끝까지 0초 이전인 자막은 뺀다.
   - 출력: SRT(`HH:MM:SS,mmm` + 번호) / VTT(`WEBVTT` + `.` 구분) / TXT(타임코드 없이 글만).
5. **text-counter** — `Array.from(text)`로 코드포인트 단위 계산(이모지 1글자). UTF-8 바이트는 `TextEncoder`,
   "한글 2 기준" 바이트는 한글 2·ASCII 1·그 밖 3. 한도 프리셋: X 280, 스레드 500, 유튜브 제목 100, 유튜브 설명 5,000, 인스타 캡션 2,200.
   해시태그는 `/#[^\s#]+/g`로 뽑아 끝 문장부호를 떼고 소문자 기준으로 중복 제거.
6. **qr-code** — `qrcode(0, ecc)`(타입 자동) + `qrcode.stringToBytes = qrcode.stringToBytesFuncs['UTF-8']` (한글 필수).
   - 내용: 링크(스킴 없으면 https:// 자동), 글자, Wi-Fi(`WIFI:T:WPA;S:…;P:…;;`, 특수문자 `\` 이스케이프), 명함(vCard 3.0).
   - SVG는 `isDark()` 모듈로 path 생성, PNG는 캔버스에 모듈을 그려 `toBlob`.
7. **youtube-thumb** — `parseVideoId()`가 watch?v=, youtu.be/, /shorts/, /embed/, /live/, 11자리 ID를 처리.
   - 5종: maxresdefault(1280×720) / sddefault(640×480) / hqdefault(480×360) / mqdefault(320×180) / default(120×90).
   - 이미지 `onerror`면 카드에 "없는 화질" 표시. 저장은 `fetch` → blob 다운로드(i.ytimg.com은 CORS `*` 허용).
8. **unit-price** — (가격+배송비) ÷ (용량×묶음). g·ml은 100g·100ml당, 개·매는 1개당으로 표시. 최대 5개, 묶음 1개/1+1(×2)/2+1(×3)/3+1(×4).
   - 입력 DOM이 곧 상태(별도 변수 없음). `#unitRows`에 input/change 위임 → `calc()`.

## 공통 규칙 (수정할 때 지킬 것)

- 디자인 토큰은 `assets/webtools.css`의 `:root`(배경 `#FAF8F5`, 잉크 `#1C1917`, 강조 `#5B21B6`, 경고 `#BE123C`). 그라데이션·이모지·모달·왼쪽 색 띠는 쓰지 않는다(알뜰 계산소와 같은 규칙).
- 390px 모바일에서 가로 스크롤이 생기지 않게 한다. 표는 `.table-scroll`로 감싼다.
- 각 페이지 `<head>`에 canonical, OG, JSON-LD 3종(WebApplication · BreadcrumbList · FAQPage)을 넣는다.
- AdSense: `ads.js`가 `https` + 비로컬 호스트일 때만 스크립트를 넣는다. 슬롯은 자동 광고(`data-ad-client`만).
- 새 라이브러리는 `vendor/`에 저장하고 `vendor/NOTICE.txt`에 라이선스를 적는다. CDN 링크를 HTML에 직접 넣지 않는다.
- 새 툴 추가 시: 폴더 생성 → 기존 페이지 헤더·푸터 복사(내비 링크는 8개+알뜰 계산소 유지, 넘치면 늘릴 것) → `tools/index.html` 목록에 row 추가 → `sitemap.xml`에 URL 추가 → 아래 검증.

## 배포·검증

```bash
# 1) 저장소 최신화
cd <repo>/lifetopicblog && git pull --ff-only

# 2) 수정 후 로컬 검증 (Playwright 필요)
python3 work/webtools_verify/verify_webtools.py     # 워크스페이스에 있는 검증 스크립트

# 3) 배포 (GitHub Pages 자동 반영, 수 분)
git add tools && git commit -m "실무 무료 웹툴 8종: …" && git push origin main

# 4) 라이브 확인
curl -s -o /dev/null -w "%{http_code}\n" https://lifetopicblog.com/tools/
```

검증 스크립트는 `tools/` 폴더를 127.0.0.1 임의 포트로 서빙하고, 허브+8개 툴을 데스크톱(1280×900)과 모바일(390×844)으로 열어
콘솔 에러 0, 페이지 에러 0, 같은 호스트 4xx 0, 가로 넘침 0을 확인한 뒤 각 툴의 실제 동작(PDF 합치기·나누기 결과 페이지 수,
이미지 압축 결과 크기, 자막 변환 문자열, QR 디코딩, 단위가격 결과 등)을 검사한다. 결과는 `work/webtools_verify/verify_report.json`.

## 알려 둘 점

- 안전영역 비율과 플랫폼 글자수 한도는 2026년 기준 **참고값**이다. 페이지에도 그렇게 표기했다. 바뀌면 `safe-zone/index.html`의 `PLATFORMS`,
  `text-counter/index.html`의 `LIMITS`만 고치면 된다.
- 유튜브 썸네일 추출은 유튜브 서버(`i.ytimg.com`)에서 이미지를 받아온다. 나머지 7종은 인터넷 없이 동작한다.
- `tools/altteul-calc/`는 별도 CSS(`assets/site.css`)·검증(`verify_web.py`)을 그대로 유지한다. 공용 CSS를 바꿔도 알뜰 계산소에는 영향이 없다.
