#!/usr/bin/env python3
"""알뜰 계산소 빌드 스크립트 (표준 라이브러리만 사용)

사용법
  python build.py                          data/deals.json 을 index.html 에 다시 주입
  python build.py --site-url https://새주소  위에 더해 모든 html·robots.txt·sitemap.xml 의 주소를 바꿈

같은 입력이면 같은 출력이 나온다(결정론). 이미 주입된 상태에서 다시 돌려도 파일이 달라지지 않는다.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_SITE = "https://raun-hub.pages.dev"

DEALS_RE = re.compile(r"(<!-- DEALS:START -->)(.*?)(<!-- DEALS:END -->)", re.S)
TABLE_RE = re.compile(r"(<!-- DEALSTABLE:START -->)(.*?)(<!-- DEALSTABLE:END -->)", re.S)
JSONLD_RE = re.compile(r"(<!-- JSONLD:DEALS:START -->)(.*?)(<!-- JSONLD:DEALS:END -->)", re.S)
MATCH_RE = re.compile(r"(<!-- DEALMATCH:START -->)(.*?)(<!-- DEALMATCH:END -->)", re.S)
MATCH_CFG = ROOT / "data" / "deal_match.json"


def won(n):
    return "{:,}원".format(int(n))


def off_percent(deal):
    """할인율. 데이터의 off 값을 그대로 쓰고, 없으면 정가·현재가로 계산한다."""
    off = deal.get("off")
    if isinstance(off, (int, float)) and off > 0:
        return int(off)
    was, price = int(deal["was"]), int(deal["price"])
    return int((was - price) * 100 / was + 0.5) if was > 0 else 0


def price_ratio(deal):
    """정가 대비 현재가 비율(%) — 비교 막대의 길이."""
    was, price = int(deal["was"]), int(deal["price"])
    if was <= 0:
        return 100
    return min(100, max(0, int(price * 100 / was + 0.5)))


def esc(s):
    return html.escape(str(s), quote=True)


def render_card(deal):
    ratio = price_ratio(deal)
    ends = str(deal.get("ends") or "").strip()
    badge = '<span class="deal-badge">{}</span>'.format(esc(ends)) if ends else ""
    return (
        '<a class="deal" href="{url}" target="_blank" rel="sponsored nofollow noopener">'
        '<span class="deal-img"><img src="{img}" alt="{name}" width="400" height="400" '
        'loading="eager" decoding="async" referrerpolicy="no-referrer"></span>'
        "{badge}"
        '<span class="deal-name">{name}</span>'
        '<span class="deal-cat">{cat}</span>'
        '<span class="deal-price"><s>정가 {was}</s><b>{price}</b><em>{off}%</em></span>'
        '<span class="deal-bar" role="img" aria-label="정가 대비 {ratio}%"><i style="width:{ratio}%"></i></span>'
        "</a>"
    ).format(
        url=esc(deal["url"]),
        img=esc(deal["img"]),
        name=esc(deal["name"]),
        cat=esc(deal["cat"]),
        was=won(deal["was"]),
        price=won(deal["price"]),
        off=off_percent(deal),
        ratio=ratio,
        badge=badge,
    )


def render_cards(deals):
    return "\n".join(render_card(d) for d in deals)


def save_amount(deal):
    """아끼는 돈 = 정가 - 할인가 (정가가 없으면 0)."""
    was, price = int(deal.get("was") or 0), int(deal["price"])
    return max(0, was - price) if was > 0 else 0


def table_order(deals):
    """비교표 기본 정렬(결정론): 할인율 내림차순 -> 아끼는 돈 내림차순 -> 이름 오름차순."""
    return sorted(deals, key=lambda d: (-off_percent(d), -save_amount(d), str(d["name"])))


def render_row(deal):
    was = int(deal.get("was") or 0)
    return (
        '<tr class="deal-row" data-off="{off}" data-price="{price_n}" data-save="{save_n}" '
        'data-was="{was_n}" data-url="{url}" data-name="{name}">'
        '<td><div class="deal-row__box"><span class="deal-row__thumb">'
        '<img src="{img}" alt="{name}" width="40" height="40" loading="lazy" decoding="async" '
        'referrerpolicy="no-referrer"></span>'
        '<span class="deal-row__txt"><a class="deal-row__link" href="{url}" target="_blank" '
        'rel="sponsored nofollow noopener">{name}</a><span class="deal-row__cat">{cat}</span></span>'
        "</div></td>"
        "<td><s>{was}</s></td>"
        "<td><b>{price}</b></td>"
        '<td class="col-off">{off}%</td>'
        '<td class="col-save"><b>{save}</b></td>'
        "</tr>"
    ).format(
        off=off_percent(deal),
        price_n=int(deal["price"]),
        save_n=save_amount(deal),
        was_n=was,
        url=esc(deal["url"]),
        name=esc(deal["name"]),
        img=esc(deal["img"]),
        cat=esc(deal["cat"]),
        was=won(was),
        price=won(deal["price"]),
        save=won(save_amount(deal)),
    )


def render_rows(deals):
    return "\n".join(render_row(d) for d in table_order(deals))


def render_jsonld(deals):
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "오늘의 핫딜 비교",
        "numberOfItems": len(deals),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": d["url"], "name": d["name"]}
            for i, d in enumerate(deals, 1)
        ],
    }
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + body + "</script>"


def inject(text, deals):
    if not DEALS_RE.search(text) or not JSONLD_RE.search(text) or not TABLE_RE.search(text):
        raise SystemExit("index.html 에서 DEALS / DEALSTABLE / JSONLD:DEALS 마커를 찾지 못했습니다.")
    text = DEALS_RE.sub(lambda m: m.group(1) + "\n" + render_cards(deals) + "\n" + m.group(3), text)
    text = TABLE_RE.sub(lambda m: m.group(1) + "\n" + render_rows(deals) + "\n" + m.group(3), text)
    text = JSONLD_RE.sub(lambda m: m.group(1) + "\n" + render_jsonld(deals) + "\n" + m.group(3), text)
    return text


def load_match_config():
    if not MATCH_CFG.exists():
        return {}
    with open(MATCH_CFG, "r", encoding="utf-8") as f:
        return json.load(f)


def match_deal(deals, spec):
    """주제별 맞춤 핫딜 1개. keys 가 상품 이름에 있으면 3점, 분류에 있으면 1점.
    점수가 같으면 할인율 → 아끼는 돈 → 먼저 나온 순(결정론)."""
    keys = [str(k) for k in (spec.get("keys") or [])]
    best = None
    for idx, d in enumerate(deals):
        name = str(d.get("name") or "")
        cat = str(d.get("cat") or "")
        score = sum(3 for k in keys if k in name) + sum(1 for k in keys if k in cat)
        rank = (score, off_percent(d), save_amount(d), -idx)
        if best is None or rank > best[0]:
            best = (rank, d)
    return (best[0][0] if best else 0), (best[1] if best else None)


def render_deal_match(deal, spec, deals):
    """계산기 결과 영역 바로 아래에 붙는 맞춤 핫딜 1개(제휴 링크)."""
    lead = esc(spec.get("lead") or "이 계산기와 함께 보는 오늘의 핫딜")
    ratio = price_ratio(deal)
    basis = str(deal.get("basis") or "").strip()
    meta = '<span class="deal-match__meta">{}</span>'.format(esc(basis)) if basis else ""
    checked = str(deal.get("checked") or "").strip() or "2026년 12월 26일"
    return ("\n".join([
        '<section class="deal-match" aria-label="이 계산기와 함께 보는 오늘의 핫딜" data-deal-index="{idx}" data-price="{price_n}">'.format(
            idx=deals.index(deal), price_n=int(deal["price"])),
        '  <p class="deal-match__eyebrow">이 계산기와 함께 보는 오늘의 핫딜 · 제휴 링크</p>',
        '  <p class="deal-match__lead">{lead}</p>'.format(lead=lead),
        '  <a class="deal-match__card" href="{url}" target="_blank" rel="sponsored nofollow noopener">'.format(url=esc(deal["url"])),
        '    <span class="deal-match__img"><img src="{img}" alt="{name}" width="160" height="160" loading="lazy" decoding="async" referrerpolicy="no-referrer"></span>'.format(
            img=esc(deal["img"]), name=esc(deal["name"])),
        '    <span class="deal-match__body">',
        '      <span class="deal-match__name">{name}</span>'.format(name=esc(deal["name"])),
        '      {meta}'.format(meta=meta),
        '      <span class="deal-match__price"><em>{off}%</em><b>{price}</b><s>정가 {was}</s></span>'.format(
            off=off_percent(deal), price=won(deal["price"]), was=won(deal.get("was") or 0)),
        '      <span class="deal-match__bar" role="img" aria-label="정가 대비 {ratio}%"><i style="width:{ratio}%"></i></span>'.format(ratio=ratio),
        '    </span>',
        '    <span class="deal-match__arrow" aria-hidden="true">→</span>',
        '  </a>',
        '  <p class="deal-match__note">가격은 {checked} 기준이며 바뀔 수 있습니다. 결제 전 판매처에서 확인하세요.</p>'.format(
            checked=esc(checked)),
        '</section>',
    ]))


def inject_deal_match(text, spec, deals):
    if not MATCH_RE.search(text):
        return text, False
    score, deal = match_deal(deals, spec)
    if deal is None:
        return text, False
    block = render_deal_match(deal, spec, deals)
    new = MATCH_RE.sub(lambda m: m.group(1) + "\n" + block + "\n" + m.group(3), text)
    return new, True


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_if_changed(path, text):
    if read(path) == text:
        return False
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return True


def targets():
    files = sorted(ROOT.rglob("*.html"))
    files = [p for p in files if "seed" not in p.relative_to(ROOT).parts and "node_modules" not in p.parts]
    for name in ("robots.txt", "sitemap.xml"):
        p = ROOT / name
        if p.exists():
            files.append(p)
    return files


def current_site_url():
    """index.html 의 canonical 에서 지금 주소(경로 포함)를 읽는다. 없으면 robots.txt, 그래도 없으면 기본 주소."""
    p = ROOT / "index.html"
    if p.exists():
        m = re.search(r'rel="canonical"\s+href="(https?://[^"]+)"', read(p))
        if m:
            return m.group(1).rstrip("/")
    p = ROOT / "robots.txt"
    if p.exists():
        m = re.search(r"Sitemap:\s*(https?://[^/\s]+)", read(p))
        if m:
            return m.group(1)
    return DEFAULT_SITE


def main():
    ap = argparse.ArgumentParser(description="알뜰 계산소 빌드")
    ap.add_argument("--site-url", help="사이트 주소를 이 값으로 바꾼다 (예: https://example.com)")
    args = ap.parse_args()

    with open(ROOT / "data" / "deals.json", "r", encoding="utf-8") as f:
        deals = json.load(f)

    index_path = ROOT / "index.html"
    write_if_changed(index_path, inject(read(index_path), deals))

    # 계산기 결과 아래 맞춤 핫딜 1개 — calc/*.html 전부에 마커가 있어야 한다
    cfg = load_match_config()
    calc_files = sorted((ROOT / "calc").glob("*.html"))
    missing, matched = [], []
    for p in calc_files:
        key = p.stem
        spec = cfg.get(key) or {}
        text = read(p)
        if not MATCH_RE.search(text):
            missing.append(p.name)
            continue
        new_text, ok = inject_deal_match(text, spec, deals)
        if not ok:
            missing.append(p.name)
            continue
        write_if_changed(p, new_text)
        score, deal = match_deal(deals, spec)
        matched.append("{}→{} ({}점)".format(key, deal["name"][:24], score))
    if missing:
        raise SystemExit("DEALMATCH 마커가 없는 계산기 페이지: " + ", ".join(missing))
    for line in matched:
        print("  맞춤 핫딜 " + line)

    replaced = 0
    site = current_site_url()
    if args.site_url:
        new = args.site_url.strip().rstrip("/")
        if not re.match(r"^https?://[^/\s]+(/[^\s]*)?$", new):
            raise SystemExit("--site-url 은 https://도메인 형식이어야 합니다.")
        old = site
        if old != new:
            for p in targets():
                text = read(p)
                count = text.count(old)
                if count:
                    replaced += count
                    write_if_changed(p, text.replace(old, new))
        site = new

    print("상품 {}개, 표 행 {}개, 치환 {}곳, 주소 {}".format(len(deals), len(table_order(deals)), replaced, site))


if __name__ == "__main__":
    sys.exit(main())
