/* 알뜰 계산소 — AdSense 로더
 * 로컬(localhost·127.0.0.1·file)에서는 스크립트 태그도 네트워크 요청도 만들지 않는다.
 * 수동 슬롯을 쓰려면 slots 에 광고 단위 ID(숫자)를 채운다. 비워 두면 자동 광고만 쓴다.
 */
(function () {
  var CFG = { client: "ca-pub-5182505633880278", slots: { top: "", mid: "", bottom: "" } };
  var h = location.hostname;
  if (location.protocol !== "https:" || h === "localhost" || h === "127.0.0.1" || h === "") return;

  var s = document.createElement("script");
  s.async = true;
  s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + CFG.client;
  s.crossOrigin = "anonymous";
  document.head.appendChild(s);

  var slots = document.querySelectorAll(".ad-slot");
  for (var i = 0; i < slots.length; i += 1) {
    var placement = slots[i].getAttribute("data-ad-placement");
    var id = CFG.slots[placement];
    var ins = slots[i].querySelector("ins.adsbygoogle");
    if (!id || !ins) continue;
    ins.setAttribute("data-ad-slot", id);
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch (e) {
      /* 광고 실패는 페이지 동작에 영향을 주지 않는다 */
    }
  }
})();
