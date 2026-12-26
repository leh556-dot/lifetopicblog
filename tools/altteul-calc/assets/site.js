/* 알뜰 계산소 — 허브 공용 스크립트 (바닐라 JS, 외부 의존 0, 네트워크 요청·저장·추적 없음)
 * 1) 헤더 가로 링크에서 지금 보는 페이지에 aria-current 를 달고 화면 안으로 스크롤한다.
 * 2) 홈 핫딜 비교표: 정렬 칩 클릭 시 행을 재정렬하고, 행을 누르면 상품 링크를 새 창으로 연다.
 */
(function () {
  var nav = document.querySelector(".site-nav");
  if (!nav) return;
  var path = location.pathname.replace(/\/index\.html$/, "/");
  var links = nav.querySelectorAll("a");
  var current = null;
  for (var i = 0; i < links.length; i += 1) {
    var p = links[i].pathname;
    if (p === path || (p.replace(/\.html$/, "") === path.replace(/\.html$/, "") && p !== "/")) {
      links[i].setAttribute("aria-current", "page");
      current = links[i];
    }
  }
  if (current && nav.scrollWidth > nav.clientWidth) {
    nav.scrollLeft = Math.max(0, current.offsetLeft - 16);
  }
})();

(function () {
  var body = document.getElementById("dealTableBody");
  if (!body) return;
  var chips = document.querySelectorAll(".sort-chips .chip[data-sort]");

  // data-sort 키 → [data 속성, 방향]. off·save·was 는 내림차순, price 는 오름차순.
  var KEYS = {
    off: ["off", -1],
    price: ["price", 1],
    save: ["save", -1],
    was: ["was", -1]
  };

  function num(row, key) {
    var n = parseFloat(row.getAttribute("data-" + key));
    return isFinite(n) ? n : 0;
  }

  function sortBy(sortKey) {
    var spec = KEYS[sortKey] || KEYS.off;
    var rows = Array.prototype.slice.call(body.querySelectorAll(".deal-row"));
    rows.sort(function (a, b) {
      var d = (num(a, spec[0]) - num(b, spec[0])) * spec[1];
      if (d !== 0) return d;
      var an = a.getAttribute("data-name") || "";
      var bn = b.getAttribute("data-name") || "";
      return an < bn ? -1 : an > bn ? 1 : 0;
    });
    for (var i = 0; i < rows.length; i += 1) body.appendChild(rows[i]);
  }

  Array.prototype.forEach.call(chips, function (chip) {
    chip.addEventListener("click", function () {
      Array.prototype.forEach.call(chips, function (c) {
        var on = c === chip;
        c.setAttribute("aria-pressed", on ? "true" : "false");
        c.classList.toggle("is-on", on);
      });
      sortBy(chip.getAttribute("data-sort"));
    });
  });

  // 링크를 직접 누른 경우는 기본 동작(링크)에 맡기고, 그 밖의 곳을 누르면 data-url 을 새 창으로 연다.
  body.addEventListener("click", function (e) {
    var t = e.target;
    if (t && t.closest && t.closest("a")) return;
    var row = t && t.closest ? t.closest(".deal-row") : null;
    if (!row || !row.dataset.url) return;
    window.open(row.dataset.url, "_blank", "noopener");
  });
})();
