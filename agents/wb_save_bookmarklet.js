// DuckDrams Whiskybase "save page" bookmarklet: source.
// Run on a Whiskybase bottle page; downloads the page's HTML as <wb_id>.html
// (the filename pull_info.py / old_blog.py expect in agents/port_cache/wb_html/).
// Built by agents/make_bookmarklet.py, same minifier rules as wb_bookmarklet.js:
// whole-line // comments only, every statement ends with a semicolon.
(function () {
  var m = /\/whisky\/(\d+)/.exec(location.pathname);
  if (!m) { alert("DuckDrams: not a Whiskybase bottle page (no /whisky/<id>/ in the URL)."); return; }
  if (!document.querySelector(".whisky-description dl")) {
    if (!confirm("DuckDrams: no bottle details found on this page (not loaded yet, or a Cloudflare check?). Save anyway?")) { return; }
  }
  // Serialise the current DOM, minus our own panels, so pull_info.py sees a plain WB page.
  var root = document.documentElement.cloneNode(true);
  Array.prototype.forEach.call(root.querySelectorAll("#dd-wb-panel, #dd-wb-toast"), function (el) { el.remove(); });
  var html = "<!DOCTYPE html>\n" + root.outerHTML;
  var blob = new Blob([html], { type: "text/html" });
  var a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = m[1] + ".html";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(function () { URL.revokeObjectURL(a.href); }, 10000);
  var t = document.getElementById("dd-wb-toast");
  if (t) { t.remove(); }
  t = document.createElement("div");
  t.id = "dd-wb-toast";
  t.textContent = "DuckDrams: saved " + m[1] + ".html";
  t.style.cssText = "position:fixed;bottom:16px;right:16px;z-index:2147483647;background:#34C1F0;color:#031C25;padding:8px 14px;border-radius:6px;font:bold 14px sans-serif;box-shadow:0 2px 10px rgba(0,0,0,.3);";
  document.body.appendChild(t);
  setTimeout(function () { t.remove(); }, 3000);
})();
