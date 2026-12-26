#!/usr/bin/env python3
"""알뜰 계산소 자동 검증 (Python 3.13 + playwright)

python verify_web.py
  - 이 폴더를 127.0.0.1 임의 포트로 서빙한 뒤 9개 경로를 모바일(390x844)·데스크톱(1280x900)으로 연다.
  - 수집: console error · pageerror · HTTP 400 이상 · requestfailed · 가로 오버플로 · JSON-LD
  - 동작: 점심값 계산, 실수령액 입력 반응, 홈의 카드/광고 슬롯/광고 스크립트
  - 추가: 320·430 폭에서도 가로 오버플로만 확인
  - 결과: verify_report.json + 화면에 한 줄 JSON. 실패 0 이면 exit 0, 아니면 exit 1.

외부 호스트(상품 이미지 등)의 로드 실패는 사이트 결함이 아니라 네트워크 상태라서
실패로 세지 않고 external_issues 로 따로 기록한다. 같은 호스트(127.0.0.1) 문제만 실패로 센다.
"""
import functools
import http.server
import json
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "screenshots"
try:
    _deals = json.loads((ROOT / "data" / "deals.json").read_text(encoding="utf-8"))
except Exception:  # noqa: BLE001
    _deals = []
DEAL_URLS = {str(d.get("url")) for d in _deals}
DEAL_NAMES = {str(d.get("name")) for d in _deals}

PATHS = [
    "/",
    "/calc/salary.html",
    "/calc/gift.html",
    "/calc/annual.html",
    "/calc/lunch.html",
    "/calc/severance.html",
    "/calc/electricity.html",
    "/calc/impulse.html",
    "/calc/yearend-tax.html",
    "/calc/youth-benefit.html",
    "/calc/freelancer-refund.html",
    "/about.html",
    "/privacy.html",
    "/contact.html",
    "/404.html",
]
VIEWPORTS = {
    "mobile": {"width": 390, "height": 844},
    "desktop": {"width": 1280, "height": 900},
}
EXTRA_WIDTHS = [320, 430]

REQUIRED_TYPES = {
    "/": {"WebSite", "ItemList"},
    "/calc/salary.html": {"WebApplication"},
    "/calc/gift.html": {"WebApplication"},
    "/calc/annual.html": {"WebApplication"},
    "/calc/lunch.html": {"WebApplication"},
    "/calc/severance.html": {"WebApplication", "FAQPage"},
    "/calc/electricity.html": {"WebApplication", "FAQPage"},
    "/calc/impulse.html": {"WebApplication", "FAQPage"},
    "/calc/yearend-tax.html": {"WebApplication", "FAQPage"},
    "/calc/youth-benefit.html": {"WebApplication", "FAQPage"},
    "/calc/freelancer-refund.html": {"WebApplication", "FAQPage"},
}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Report:
    def __init__(self):
        self.checks = 0
        self.failures = []
        self.console_errors = 0
        self.pageerrors = 0
        self.http_errors = 0
        self.requestfailed = 0
        self.overflow = 0
        self.external_issues = []

    def check(self, name, ok, detail=""):
        self.checks += 1
        if not ok:
            self.failures.append({"check": name, "detail": str(detail)[:400]})
        return ok


def is_local(url, host):
    try:
        return urlparse(url).hostname in (host, None, "")
    except Exception:
        return False


def types_of(node, found):
    if isinstance(node, list):
        for n in node:
            types_of(n, found)
    elif isinstance(node, dict):
        t = node.get("@type")
        if isinstance(t, str):
            found.add(t)
        elif isinstance(t, list):
            found.update(x for x in t if isinstance(x, str))
        for key in ("@graph", "mainEntity", "itemListElement"):
            if key in node:
                types_of(node[key], found)


def launch(p):
    attempts = [{"channel": "chrome"}, {}, {"channel": "msedge"}]
    errors = []
    for kw in attempts:
        try:
            browser = p.chromium.launch(**kw)
            return browser, (kw.get("channel") or "chromium")
        except Exception as e:  # noqa: BLE001
            errors.append("{}: {}".format(kw or "chromium", str(e).splitlines()[0]))
    raise RuntimeError("브라우저를 띄우지 못했습니다 — " + " | ".join(errors))


def visit(context, base, host, path, rep, label, full_checks=True):
    page = context.new_page()
    tag = "{} {}".format(label, path)
    requests = []

    def on_console(msg):
        if msg.type != "error":
            return
        url = (msg.location or {}).get("url", "")
        if is_local(url, host):
            rep.console_errors += 1
            rep.failures.append({"check": tag + " console error", "detail": msg.text[:300]})
            rep.checks += 1
        else:
            rep.external_issues.append({"page": tag, "kind": "console", "detail": msg.text[:160]})

    def on_pageerror(err):
        rep.pageerrors += 1
        rep.failures.append({"check": tag + " pageerror", "detail": str(err)[:300]})
        rep.checks += 1

    def on_response(resp):
        if resp.status >= 400:
            if is_local(resp.url, host):
                rep.http_errors += 1
                rep.failures.append({"check": tag + " http " + str(resp.status), "detail": resp.url})
                rep.checks += 1
            else:
                rep.external_issues.append({"page": tag, "kind": "http " + str(resp.status), "detail": resp.url[:160]})

    def on_failed(req):
        if is_local(req.url, host):
            rep.requestfailed += 1
            rep.failures.append({"check": tag + " requestfailed", "detail": req.url})
            rep.checks += 1
        else:
            rep.external_issues.append({"page": tag, "kind": "requestfailed", "detail": req.url[:160]})

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("response", on_response)
    page.on("requestfailed", on_failed)
    page.on("request", lambda r: requests.append(r.url))

    resp = page.goto(base + path, wait_until="load", timeout=45000)
    page.wait_for_timeout(400)
    rep.check(tag + " 응답 200", resp is not None and resp.status == 200, resp.status if resp else "no response")

    over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    ok = over <= 1
    if not ok:
        rep.overflow += 1
    rep.check(tag + " 가로 오버플로 없음", ok, "scrollWidth 가 innerWidth 보다 {}px 큼".format(over))

    if not full_checks:
        page.close()
        return None

    # JSON-LD
    blocks = page.eval_on_selector_all(
        'script[type="application/ld+json"]', "els => els.map(e => e.textContent)"
    )
    found = set()
    parse_ok = True
    for raw in blocks:
        try:
            types_of(json.loads(raw), found)
        except Exception as e:  # noqa: BLE001
            parse_ok = False
            rep.check(tag + " JSON-LD 파싱", False, str(e))
    if blocks:
        rep.check(tag + " JSON-LD 파싱", parse_ok)
    need = REQUIRED_TYPES.get(path)
    if need:
        rep.check(tag + " JSON-LD 필수 @type " + "/".join(sorted(need)), need <= found, "found=" + ",".join(sorted(found)))

    # 광고: 로컬에서는 스크립트도 요청도 없어야 한다
    n_ads = page.locator('script[src*="adsbygoogle"]').count()
    rep.check(tag + " adsbygoogle 스크립트 0개", n_ads == 0, n_ads)
    rep.check(
        tag + " 광고 네트워크 요청 0건",
        not any("googlesyndication" in u or "doubleclick" in u for u in requests),
        [u for u in requests if "googlesyndication" in u][:2],
    )

    # 공통 구조
    rep.check(tag + " canonical", page.locator('link[rel="canonical"]').count() == 1)
    rep.check(tag + " 공용 헤더·푸터", page.locator(".site-header").count() == 1 and page.locator(".site-footer").count() == 1)

    # 페이지별 동작
    if path == "/":
        rep.check(tag + " .deal 카드 10개", page.locator(".deal").count() == 10, page.locator(".deal").count())
        rep.check(tag + " 계산기 10개", page.locator(".calc-list .row").count() == 10, page.locator(".calc-list .row").count())
        rep.check(tag + " 내비 10개", page.locator(".site-nav a").count() == 10, page.locator(".site-nav a").count())
        slots = page.locator(".ad-slot").count()
        rep.check(tag + " .ad-slot ≥ 2", slots >= 2, slots)
        h = page.evaluate("Math.min(...Array.from(document.querySelectorAll('.ad-slot')).map(e => e.getBoundingClientRect().height))")
        rep.check(tag + " 광고 슬롯 높이 110px 이상", h >= 109, h)
        tiny = page.evaluate(
            "Array.from(document.querySelectorAll('.deal-img')).filter(e => { const r = e.getBoundingClientRect(); return Math.abs(r.width - r.height) > 1; }).length"
        )
        rep.check(tag + " 상품 이미지 박스 1:1", tiny == 0, tiny)
        small = page.evaluate(
            "Array.from(document.querySelectorAll('.row, .deal, .site-nav a, .site-footer__nav a')).filter(e => e.getBoundingClientRect().height < 44).length"
        )
        rep.check(tag + " 터치 대상 44px 이상", small == 0, small)
        page.evaluate("""async () => {
          const imgs = Array.from(document.images);
          await Promise.all(imgs.map(i => (i.complete && i.naturalWidth) ? null : new Promise(res => {
            i.addEventListener('load', res, {once: true});
            i.addEventListener('error', res, {once: true});
            setTimeout(res, 8000);
          })));
        }""")
        if label == "desktop":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "home_desktop.png"))
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.evaluate("""async () => {
              const step = Math.max(200, window.innerHeight * 0.8);
              for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
                window.scrollTo(0, y);
                await new Promise(r => setTimeout(r, 120));
              }
              window.scrollTo(0, 0);
              await new Promise(r => setTimeout(r, 200));
            }""")
            page.screenshot(path=str(SHOTS / "home_mobile.png"), full_page=True)

    if path == "/calc/lunch.html":
        before = page.inner_text("#lunch-result-month")
        rep.check(tag + " 기본값 월 240,000원", "240,000" in before, before)
        page.evaluate(
            """() => {
                const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
                set('lunch-price', '12000'); set('lunch-days', '20');
            }"""
        )
        rep.check(tag + " 12000×20 → 240,000", "240,000" in page.inner_text("#lunch-result-month"), page.inner_text("#lunch-result-month"))
        page.evaluate(
            """() => {
                const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
                set('lunch-price', '10000'); set('lunch-days', '10');
            }"""
        )
        month = page.inner_text("#lunch-result-month")
        year = page.inner_text("#lunch-result-year")
        rep.check(tag + " 값 변경 즉시 갱신(월 100,000 / 연 1,200,000)", "100,000" in month and "1,200,000" in year, month + " / " + year)
        page.evaluate(
            """() => {
                const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
                set('lunch-price', '12000'); set('lunch-days', '20');
            }"""
        )
        save = page.inner_text("#lunch-result-save")
        rep.check(tag + " 절약액 60,000원", "60,000" in save, save)
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.evaluate("""async () => {
              const step = Math.max(200, window.innerHeight * 0.8);
              for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
                window.scrollTo(0, y);
                await new Promise(r => setTimeout(r, 120));
              }
              window.scrollTo(0, 0);
              await new Promise(r => setTimeout(r, 200));
            }""")
            page.screenshot(path=str(SHOTS / "lunch_mobile.png"), full_page=True)

    if path == "/calc/salary.html":
        before = page.inner_text("body")
        page.evaluate(
            """() => { const e = document.getElementById('wg-hourly'); e.value = '10700'; e.dispatchEvent(new Event('input', {bubbles: true})); }"""
        )
        page.wait_for_timeout(250)
        after = page.inner_text("body")
        rep.check(tag + " 시급 10700 입력 후 결과 변화", before != after)

    if path == "/calc/gift.html":
        rep.check(tag + " 경조사 앱 렌더", page.locator("#app .dash").count() == 1)
    if path == "/calc/annual.html":
        rep.check(tag + " 연차수당 결과 표시", "원" in page.inner_text("#al-total"), page.inner_text("#al-total"))

    # 계산기 7종 공통: 헤더 내비 7개, 결과 영역 바로 아래 맞춤 핫딜 1개(제휴 링크, deals.json 상품)
    if path.startswith("/calc/"):
        nav_n = page.locator(".site-nav a").count()
        rep.check(tag + " 내비 10개", nav_n == 10, nav_n)
        more_n = page.locator(".more-calcs__list a").count()
        rep.check(tag + " 관련 계산기 10개", more_n == 10, more_n)
        dm = page.locator(".deal-match").count()
        rep.check(tag + " 맞춤 핫딜 1개", dm == 1, dm)
        if dm == 1:
            card = page.locator(".deal-match__card")
            href = card.get_attribute("href") or ""
            rel = card.get_attribute("rel") or ""
            name = page.locator(".deal-match__name").inner_text().strip()
            rep.check(tag + " 핫딜 링크가 deals.json 상품", href in DEAL_URLS and name in DEAL_NAMES, href[:80])
            rep.check(tag + " 제휴 고지(rel=sponsored)", "sponsored" in rel and "nofollow" in rel, rel)
            pos = page.evaluate("""() => {
              const dm = document.querySelector('.deal-match');
              const res = document.querySelector('.result-hero, .ps-kpis');
              const panel = document.querySelector('.panel');
              if (!dm || !res) return {after: false, before: false};
              const a = !!(res.compareDocumentPosition(dm) & Node.DOCUMENT_POSITION_FOLLOWING);
              const b = panel ? !!(dm.compareDocumentPosition(panel) & Node.DOCUMENT_POSITION_FOLLOWING) : true;
              return {after: a, before: b};
            }""")
            rep.check(tag + " 결과 바로 아래(입력 전)", pos.get("after") and pos.get("before"), pos)
            img_ok = page.evaluate("""() => { const i = document.querySelector('.deal-match__img img'); if (!i) return false; const r = i.parentElement.getBoundingClientRect(); return r.width >= 60 && Math.abs(r.width - r.height) <= 1; }""")
            rep.check(tag + " 핫딜 썸네일 정사각", img_ok)
            rep.check(tag + " 결제 전 가격 고지", "기준" in page.locator(".deal-match__note").inner_text())
            h = page.locator(".deal-match__card").bounding_box()
            rep.check(tag + " 핫딜 카드 터치 44px 이상", bool(h) and h["height"] >= 44, h["height"] if h else 0)

    if path == "/calc/severance.html":
        rep.check(tag + " 기본값 퇴직금 14,681,954원", "14,681,954" in page.inner_text("#sev-result"), page.inner_text("#sev-result"))
        page.evaluate("""() => {
            const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
            set('sev-start', '2025-01-01'); set('sev-end', '2025-06-30');
        }""")
        rep.check(tag + " 1년 미만 → 0원", "0원" in page.inner_text("#sev-result"), page.inner_text("#sev-result"))
        rep.check(tag + " 1년 미만 안내 표시", page.locator("#sev-warn").is_visible())
        page.evaluate("""() => {
            const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
            set('sev-start', '2022-01-01'); set('sev-end', '2026-12-31'); set('sev-monthly', '3000000'); set('sev-bonus', '3000000');
        }""")
        rep.check(tag + " 상여 포함 19,575,938원", "19,575,938" in page.inner_text("#sev-result"), page.inner_text("#sev-result"))
        page.evaluate("""() => {
            const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
            set('sev-bonus', '0');
        }""")
        rep.check(tag + " 상여 0 → 14,681,954원 복귀", "14,681,954" in page.inner_text("#sev-result"), page.inner_text("#sev-result"))
        rep.check(tag + " 근속연수 표시", "5년" in page.inner_text("#sev-years"), page.inner_text("#sev-years"))
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "severance_mobile.png"), full_page=True)

    if path == "/calc/electricity.html":
        rep.check(tag + " 기본 350kWh → 70,640원", "70,640" in page.inner_text("#el-result"), page.inner_text("#el-result"))
        rep.check(tag + " 10% 절약 9,020원", "9,020" in page.inner_text("#el-save10"), page.inner_text("#el-save10"))
        for kwh, want in [("300", "57,760"), ("400", "83,530"), ("401", "90,310"), ("500", "126,160"), ("200", "31,220"), ("1200", "545,580")]:
            page.evaluate("""(v) => { const e = document.getElementById('el-kwh'); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }""", kwh)
            got = page.inner_text("#el-result")
            rep.check(tag + " " + kwh + "kWh → " + want + "원", want in got, got)
        page.evaluate("""() => { const e = document.getElementById('el-kwh'); e.value = '350'; e.dispatchEvent(new Event('input', {bubbles: true})); }""")
        page.click('.chip[data-season="summer"]')
        rep.check(tag + " 여름 350kWh → 59,980원", "59,980" in page.inner_text("#el-result"), page.inner_text("#el-result"))
        page.click('.chip[data-season="winter"]')
        page.click('.chip[data-svc="high"]')
        rep.check(tag + " 고압 350kWh → 60,010원", "60,010" in page.inner_text("#el-result"), page.inner_text("#el-result"))
        page.click('.chip[data-svc="low"]')
        rep.check(tag + " 저압 복귀 70,640원", "70,640" in page.inner_text("#el-result"), page.inner_text("#el-result"))
        rep.check(tag + " 슈퍼유저 행 숨김(350kWh)", not page.locator("#el-row-super-li").is_visible())
        page.evaluate("""() => { const e = document.getElementById('el-kwh'); e.value = '1200'; e.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 1200kWh 슈퍼유저 행 표시", page.locator("#el-row-super-li").is_visible())
        page.evaluate("""() => { const e = document.getElementById('el-kwh'); e.value = '350'; e.dispatchEvent(new Event('input', {bubbles: true})); }""")
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "electricity_mobile.png"), full_page=True)

    if path == "/calc/impulse.html":
        rep.check(tag + " 기본 46점", "46점" in page.inner_text("#im-score"), page.inner_text("#im-score"))
        rep.check(tag + " 기본 3시간 39분", "3시간 39분" in page.inner_text("#im-work"), page.inner_text("#im-work"))
        rep.check(tag + " 기본 판정 72시간", "72시간" in page.inner_text("#im-verdict"), page.inner_text("#im-verdict"))
        page.click('.chip[data-sim="yes"]')
        rep.check(tag + " 비슷한 물건 있음 → 64점", "64점" in page.inner_text("#im-score"), page.inner_text("#im-score"))
        page.click('.chip[data-sim="no"]')
        page.evaluate("""() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }; set('im-days', '3'); }""")
        rep.check(tag + " 3일 고민 → 31점", "31점" in page.inner_text("#im-score"), page.inner_text("#im-score"))
        rep.check(tag + " 판정 지금 사도 괜찮아요", "지금 사도 괜찮아요" in page.inner_text("#im-verdict"), page.inner_text("#im-verdict"))
        page.evaluate("""() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }; set('im-days', '3'); set('im-price', '9900'); }""")
        rep.check(tag + " 3일 고민 + 9,900원 → 23점", "23점" in page.inner_text("#im-score"), page.inner_text("#im-score"))
        page.evaluate("""() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }; set('im-days', '0'); set('im-price', '39000'); }""")
        rep.check(tag + " 오늘 핫딜 최저가 문구", "3,900원" in page.inner_text("#im-alts"), page.inner_text("#im-alts")[:120])
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "impulse_mobile.png"), full_page=True)

    if path == "/calc/yearend-tax.html":
        rep.check(tag + " 기본 세액공제 2,374,000원", "2,374,000원" in page.inner_text("#yj-total"), page.inner_text("#yj-total"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; s('yj-kids', '2'); }""")
        rep.check(tag + " 자녀 2명 → 2,674,000원", "2,674,000원" in page.inner_text("#yj-total"), page.inner_text("#yj-total"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }; s('yj-salary', '60000000'); }""")
        rep.check(tag + " 자녀 2명·총급여 6,000만 → 2,350,000원", "2,350,000원" in page.inner_text("#yj-total"), page.inner_text("#yj-total"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); }; s('yj-salary', '50000000'); s('yj-rent', '0'); const k = document.getElementById('yj-kids'); k.value = '1'; k.dispatchEvent(new Event('change', {bubbles: true})); }""")
        rep.check(tag + " 월세 0·자녀 1명 → 표준세액공제 포함 1,280,000원", "1,280,000원" in page.inner_text("#yj-total") and "130,000원" in page.inner_text("#yj-sub-standard"), page.inner_text("#yj-total") + " / " + page.inner_text("#yj-sub-standard"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; s('yj-marry', 'yes'); }""")
        rep.check(tag + " 혼인세액공제 → 1,780,000원", "1,780,000원" in page.inner_text("#yj-total"), page.inner_text("#yj-total"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; s('yj-marry', 'no'); s('yj-kids', '1'); const r = document.getElementById('yj-rent'); r.value = '7200000'; r.dispatchEvent(new Event('input', {bubbles: true})); const x = document.getElementById('yj-salary'); x.value = '90000000'; x.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 총급여 9,000만 → 월세 공제 제외 970,000원", "970,000원" in page.inner_text("#yj-total"), page.inner_text("#yj-total"))
        rep.check(tag + " 총급여 8,000만 초과 안내", "8,000만원을 넘으면" in page.inner_text("#yj-warn"), page.inner_text("#yj-warn")[:120])
        page.evaluate("""() => { const c = document.getElementById('yj-c-medical'); c.checked = true; c.dispatchEvent(new Event('change', {bubbles: true})); }""")
        rep.check(tag + " 체크리스트 → 준비서류 표시", "의료비 납입증명서" in page.inner_text("#yj-docs"), page.inner_text("#yj-docs")[:120])
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "yearend-tax_mobile.png"), full_page=True)

    if path == "/calc/youth-benefit.html":
        rep.check(tag + " 기본 가능성 높음 3개", "가능성 높음 3개" in page.inner_text("#yt-sum"), page.inner_text("#yt-sum"))
        rep.check(tag + " 기본 확인 필요 3개", "3개" in page.inner_text("#yt-sub-check"), page.inner_text("#yt-sub-check"))
        rep.check(tag + " 기본 해당 없음 2개", "2개" in page.inner_text("#yt-sub-no"), page.inner_text("#yt-sub-no"))
        rep.check(tag + " 8개 제도 카드", page.locator("#yt-list .yt-card").count() == 8, page.locator("#yt-list .yt-card").count())
        rep.check(tag + " 국민취업지원 가능성 높음", page.locator('.yt-card[data-prog="kua"] .yt-badge').inner_text() == "가능성 높음", page.locator('.yt-card[data-prog="kua"] .yt-badge').inner_text())
        page.evaluate("""() => { const e = document.getElementById('yt-age'); e.value = '40'; e.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 만 40세 → 가능성 높음 1개", "가능성 높음 1개" in page.inner_text("#yt-sum"), page.inner_text("#yt-sum"))
        rep.check(tag + " 만 40세 → 확인 필요 2개", "2개" in page.inner_text("#yt-sub-check"), page.inner_text("#yt-sub-check"))
        rep.check(tag + " 만 40세 → 해당 없음 5개", "5개" in page.inner_text("#yt-sub-no"), page.inner_text("#yt-sub-no"))
        rep.check(tag + " 만 40세 청년월세 해당 없음", page.locator('.yt-card[data-prog="rent"] .yt-badge').inner_text() == "해당 없음", page.locator('.yt-card[data-prog="rent"] .yt-badge').inner_text())
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; const a = document.getElementById('yt-age'); a.value = '27'; a.dispatchEvent(new Event('input', {bubbles: true})); s('yt-job', 'employed'); const inc = document.getElementById('yt-income'); inc.value = '2400'; inc.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 재직 → 청년내일저축 확인 필요", page.locator('.yt-card[data-prog="savings"] .yt-badge').inner_text() == "확인 필요", page.locator('.yt-card[data-prog="savings"] .yt-badge').inner_text())
        rep.check(tag + " 재직 → 국민취업 해당 없음", page.locator('.yt-card[data-prog="kua"] .yt-badge').inner_text() == "해당 없음", page.locator('.yt-card[data-prog="kua"] .yt-badge').inner_text())
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "youth-benefit_mobile.png"), full_page=True)

    if path == "/calc/freelancer-refund.html":
        rep.check(tag + " 기본 추가 납부", "추가 납부" in page.inner_text("#fr-eyebrow"), page.inner_text("#fr-eyebrow"))
        rep.check(tag + " 기본 764,500원", "764,500원" in page.inner_text("#fr-amount"), page.inner_text("#fr-amount"))
        rep.check(tag + " 기본 기납부 990,000원", "990,000원" in page.inner_text("#fr-paid"), page.inner_text("#fr-paid"))
        page.evaluate("""() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; s('fr-dep', '1'); const u = document.getElementById('fr-umb'); u.value = '5000000'; u.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 부양가족 1 + 노란우산 500만 → 예상 환급 209,000원", "예상 환급" in page.inner_text("#fr-eyebrow") and "209,000원" in page.inner_text("#fr-amount"), page.inner_text("#fr-eyebrow") + " " + page.inner_text("#fr-amount"))
        page.evaluate("""() => { const e = document.getElementById('fr-sincere'); e.value = 'yes'; e.dispatchEvent(new Event('change', {bubbles: true})); }""")
        rep.check(tag + " 성실사업자 → 264,000원", "264,000원" in page.inner_text("#fr-amount"), page.inner_text("#fr-amount"))
        page.evaluate("""() => { const u = document.getElementById('fr-umb'); u.value = '10000000'; u.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 노란우산 한도 초과 안내", "한도" in page.inner_text("#fr-warn"), page.inner_text("#fr-warn")[:120])
        page.evaluate("""() => { const e = document.getElementById('fr-sincere'); e.value = 'no'; e.dispatchEvent(new Event('change', {bubbles: true})); const u = document.getElementById('fr-umb'); u.value = '0'; u.dispatchEvent(new Event('input', {bubbles: true})); const d = document.getElementById('fr-dep'); d.value = '0'; d.dispatchEvent(new Event('change', {bubbles: true})); const x = document.getElementById('fr-exp'); x.value = '40000000'; x.dispatchEvent(new Event('input', {bubbles: true})); }""")
        rep.check(tag + " 필요경비 > 총수입 안내", "필요경비가 총수입보다 큽니다" in page.inner_text("#fr-warn"), page.inner_text("#fr-warn")[:120])
        if label == "mobile":
            SHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SHOTS / "freelancer-refund_mobile.png"), full_page=True)

    page.close()
    return True


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(json.dumps({"pass": False, "error": "playwright 가 설치돼 있지 않습니다"}, ensure_ascii=False))
        return 2

    rep = Report()
    server = start_server()
    host, port = server.server_address
    base = "http://{}:{}".format(host, port)
    started = time.time()
    browser_name = ""
    try:
        with sync_playwright() as p:
            browser, browser_name = launch(p)
            for label, vp in VIEWPORTS.items():
                context = browser.new_context(viewport=vp, locale="ko-KR")
                for path in PATHS:
                    try:
                        visit(context, base, host, path, rep, label)
                    except Exception as e:  # noqa: BLE001
                        rep.check("{} {} 방문".format(label, path), False, e)
                context.close()
            for w in EXTRA_WIDTHS:
                context = browser.new_context(viewport={"width": w, "height": 800}, locale="ko-KR")
                for path in PATHS:
                    try:
                        visit(context, base, host, path, rep, "w{}".format(w), full_checks=False)
                    except Exception as e:  # noqa: BLE001
                        rep.check("w{} {} 방문".format(w, path), False, e)
                context.close()
            browser.close()
    except Exception as e:  # noqa: BLE001
        rep.check("브라우저 실행", False, e)
    finally:
        server.shutdown()

    summary = {
        "pass": len(rep.failures) == 0,
        "checks": rep.checks,
        "fail": len(rep.failures),
        "console_errors": rep.console_errors,
        "pageerrors": rep.pageerrors,
        "http_errors": rep.http_errors,
        "requestfailed": rep.requestfailed,
        "overflow": rep.overflow,
        "external_issues": len(rep.external_issues),
        "browser": browser_name,
        "seconds": round(time.time() - started, 1),
    }
    report = dict(summary)
    report["failures"] = rep.failures
    report["external_issue_list"] = rep.external_issues[:50]
    report["paths"] = PATHS
    report["viewports"] = VIEWPORTS
    with open(ROOT / "verify_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False))
    for fail in rep.failures:
        print("FAIL:", fail["check"], "—", fail["detail"])
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
