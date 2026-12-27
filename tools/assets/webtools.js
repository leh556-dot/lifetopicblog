/* 실무 무료 웹툴 — 공용 스크립트 (바닐라 JS, 외부 의존 0, 네트워크 요청·저장·추적 없음)
 * 모든 툴 페이지가 함께 쓰는 작은 도우미만 둔다.
 */
(function () {
  "use strict";

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function fmtBytes(n) {
    if (!isFinite(n)) return "-";
    if (n < 1024) return Math.round(n) + "B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(n < 10240 ? 1 : 0) + "KB";
    return (n / 1024 / 1024).toFixed(2) + "MB";
  }

  function fmtNum(n) {
    if (!isFinite(n)) return "-";
    return Math.round(n).toLocaleString("ko-KR");
  }

  function fmtWon(n) {
    if (!isFinite(n)) return "-";
    var r = Math.round(n * 100) / 100;
    var s = (Math.abs(r - Math.round(r)) < 0.005) ? String(Math.round(r)) : r.toFixed(r >= 100 ? 1 : 2);
    return Number(s).toLocaleString("ko-KR") + "원";
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  var toastTimer = null;
  function toast(msg) {
    var el = document.getElementById("wtToast");
    if (!el) {
      el = document.createElement("div");
      el.id = "wtToast";
      el.className = "wt-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add("is-show");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("is-show"); }, 2200);
  }

  function downloadBlob(blob, filename) {
    var a = document.createElement("a");
    var url = URL.createObjectURL(blob);
    a.href = url;
    a.download = filename;
    a.rel = "noopener";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 30000);
  }

  function downloadText(text, filename, mime) {
    downloadBlob(new Blob([text], { type: (mime || "text/plain") + ";charset=utf-8" }), filename);
  }

  function copyText(text, okMsg) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-1000px";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      ta.remove();
      toast(ok ? (okMsg || "복사했습니다") : "복사에 실패했습니다. 직접 선택해 복사해 주세요");
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { toast(okMsg || "복사했습니다"); }, fallback);
    } else {
      fallback();
    }
  }

  function safeName(name, fallback) {
    return String(name || "").replace(/[\\/:*?"<>|]+/g, "_").replace(/\s+/g, " ").trim().slice(0, 80) || (fallback || "file");
  }

  function debounce(fn, ms) {
    var t = null;
    return function () {
      var args = arguments, self = this;
      if (t) clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, args); }, ms);
    };
  }

  // 헤더 가로 내비: 지금 보는 페이지에 aria-current 를 달고 화면 안으로 스크롤
  document.addEventListener("DOMContentLoaded", function () {
    var nav = document.querySelector(".site-nav");
    if (!nav) return;
    var path = location.pathname.replace(/index\.html$/, "");
    if (path.slice(-1) !== "/") path += "/";
    var links = nav.querySelectorAll("a");
    var current = null;
    for (var i = 0; i < links.length; i += 1) {
      var p = links[i].pathname;
      if (p.slice(-1) !== "/") p += "/";
      if (p === path) {
        links[i].setAttribute("aria-current", "page");
        current = links[i];
      }
    }
    if (current && nav.scrollWidth > nav.clientWidth) {
      nav.scrollLeft = Math.max(0, current.offsetLeft - 16);
    }
  });

  window.WT = {
    $: $, $$: $$, fmtBytes: fmtBytes, fmtNum: fmtNum, fmtWon: fmtWon, esc: esc,
    toast: toast, downloadBlob: downloadBlob, downloadText: downloadText,
    copyText: copyText, safeName: safeName, debounce: debounce
  };
})();
