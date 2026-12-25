// DuckDrams Whiskybase bookmarklet: source.
// Run on a Whiskybase bottle page; shows a bottles.yml entry and copies it to the clipboard.
// Build with agents/make_bookmarklet.py, which inserts the data (__DATA__) and minifies:
// whole-line "//" comments are dropped and lines are joined with spaces, so
// - only use whole-line // comments (never inline after code),
// - end every statement with a semicolon.
(function () {
  var DB = __DATA__;

  // ---------- helpers ----------
  function deacc(s) { return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function norm(s) { return deacc(s).toLowerCase().replace(/^the\s+/, "").replace(/[^a-z0-9]+/g, ""); }
  function slug(s) { return deacc(s).toLowerCase().replace(/['’]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""); }
  function txt(el) { return el ? el.textContent.replace(/\s+/g, " ").trim() : ""; }
  function intOf(s) { var m = /\d+/.exec(s || ""); return m ? parseInt(m[0], 10) : null; }
  function yearOf(s) { var m = /\b(1[89]|20)\d\d\b/.exec(s || ""); return m ? parseInt(m[0], 10) : null; }
  function yv(v) {
    if (v === null || v === undefined || v === "") { return ""; }
    if (typeof v === "number" || typeof v === "boolean") { return String(v); }
    var plain = /^[A-Za-z0-9À-ɏ][A-Za-z0-9À-ɏ .,'’()&\/+-]*$/.test(v);
    var risky = /^(yes|no|true|false|null|on|off|y|n)$/i.test(v) || /^[-+]?[\d.]+$/.test(v);
    return (plain && !risky) ? v : JSON.stringify(v);
  }
  var out = [];
  function L(indent, key, val, comment) {
    var s = "  ".repeat(indent) + key + ":";
    var v = yv(val);
    if (v !== "") { s += " " + v; }
    if (comment) { s += " # " + comment; }
    out.push(s);
  }

  // ---------- lookup tables from the repo data ----------
  var producerByName = {};
  var producerIds = [];
  DB.producers.forEach(function (p) {
    producerIds.push(p[0]);
    if (!p[1]) { return; }
    var k = norm(p[1]);
    (producerByName[k] = producerByName[k] || []).push(p[0]);
  });
  var bottlerByName = {};
  var bottlerByCode = {};
  var bottlerIds = [];
  DB.bottlers.forEach(function (b) {
    bottlerIds.push(b[0]);
    if (b[1]) { bottlerByName[norm(b[1])] = b[0]; }
    (b[2] || []).forEach(function (c) { bottlerByCode[norm(c)] = b[0]; });
  });

  // ---------- read the page ----------
  var box = document.querySelector(".whisky-description dl");
  if (!box) { alert("DuckDrams: no Whiskybase bottle details found on this page."); return; }
  var F = {};
  var links = {};
  var dts = box.querySelectorAll("dt");
  for (var i = 0; i < dts.length; i++) {
    var dd = dts[i].nextElementSibling;
    if (!dd || dd.tagName !== "DD") { continue; }
    var label = txt(dts[i]);
    F[label] = txt(dd);
    links[label] = Array.prototype.map.call(dd.querySelectorAll("a"), txt);
  }
  var icons = Array.prototype.map.call(box.querySelectorAll("img[title]"), function (im) { return im.getAttribute("title").toLowerCase(); });
  function has(re) { return icons.some(function (t) { return re.test(t); }); }

  var pathId = /\/whisky\/(\d+)/.exec(location.pathname);
  var wbId = intOf(F["Whiskybase ID"]) || (pathId ? parseInt(pathId[1], 10) : null);

  // ---------- producer ----------
  var distNames = (links["Distillery"] && links["Distillery"].length) ? links["Distillery"] : (F["Distillery"] ? [F["Distillery"]] : []);
  var producer = null;
  var prodComment = "";
  var newProducer = null;
  if (distNames.length === 1) {
    var dn = distNames[0];
    var cands = (producerByName[norm(dn)] || []).slice();
    if (producerIds.indexOf(slug(dn)) >= 0 && cands.indexOf(slug(dn)) < 0) { cands.push(slug(dn)); }
    if (cands.length) {
      producer = cands[0];
      if (cands.length > 1) { prodComment = "check! alternatives: " + cands.slice(1).join(", "); }
    } else {
      producer = slug(dn);
      prodComment = "check! new producer, see bottom";
      newProducer = { id: producer, name: dn };
    }
  } else if (distNames.length > 1) {
    prodComment = "check! several distilleries on WB: " + distNames.join(", ");
  } else {
    prodComment = "check! no distillery on WB (blend?)";
  }

  // ---------- bottler ----------
  var bRaw = F["Bottler"] || "";
  var bm = /^(.*?)\s*\(([^)]+)\)$/.exec(bRaw);
  var bName = bm ? bm[1] : bRaw;
  var bAbbr = bm ? bm[2] : "";
  var bottler = null;
  var botComment = "";
  var newBottler = null;
  if (!bName || /^distillery bottling$/i.test(bName)) {
    bAbbr = "";
  } else if (bottlerByName[norm(bName)]) {
    bottler = bottlerByName[norm(bName)];
  } else if (bAbbr && bottlerByCode[norm(bAbbr)]) {
    // matched via wb_code in bottlers.yml (WB name differs from ours, e.g. "Phil & Simon Thompson (PST)")
    bottler = bottlerByCode[norm(bAbbr)];
  } else if (bottlerIds.indexOf(slug(bName)) >= 0) {
    bottler = slug(bName);
  } else {
    bottler = slug(bName);
    botComment = "check! new bottler, see bottom";
    newBottler = { id: bottler, name: bName };
  }

  // ---------- numbers & flags ----------
  var age = intOf(F["Stated Age"]);
  var ageComment = "";
  if (age === null && F["Calculated age"]) { age = intOf(F["Calculated age"]); ageComment = "calculated by WB, not stated"; }
  var vintage = yearOf(F["Vintage"]);
  var bottled = yearOf(F["Bottled"]);
  var abv = F["Strength"] ? parseFloat(F["Strength"].replace(",", ".")) : null;
  if (isNaN(abv)) { abv = null; }
  var outturn = intOf(F["Number of bottles"]);
  var size = 700;
  var sizeComment = "";
  var sm = /([\d.,]+)\s*(ml|cl|ltr|liter|litre|l)\b/i.exec(F["Size"] || "");
  if (sm) {
    var q = parseFloat(sm[1].replace(",", "."));
    var u = sm[2].toLowerCase();
    size = Math.round(u === "ml" ? q : (u === "cl" ? q * 10 : q * 1000));
  } else if (F["Size"]) {
    sizeComment = "check! WB says " + F["Size"];
  }
  var natural = has(/uncolou?red/) ? true : (has(/^colou?red$/) ? false : null);
  var ucf = has(/non.?chill/) ? true : (has(/chill.?filtered/) ? false : null);
  var batching = has(/single cask/) ? "single-cask" : null;

  // ---------- image ----------
  var img = document.querySelector('img[src*="-big.jpg"]');
  var imgUrl = img ? img.src : null;
  if (!imgUrl) {
    Array.prototype.forEach.call(document.querySelectorAll('script[type="application/ld+json"]'), function (s) {
      try {
        var j = JSON.parse(s.textContent);
        if (!imgUrl && j && typeof j.image === "string") { imgUrl = j.image.replace(/-normal\.png$/, "-big.jpg"); }
      } catch (e) { }
    });
  }

  // ---------- key: <producer>-<age|vintage>-<bottler abbrev> ----------
  var keyParts = [producer || slug(F["Bottling series"]) || "bottle"];
  var agePart = (age !== null) ? age : (vintage || bottled);
  if (agePart) { keyParts.push(agePart); }
  if (bAbbr) { keyParts.push(slug(bAbbr)); }
  var key = keyParts.join("-");
  var keyComment = (DB.bottleKeys.indexOf(key) >= 0) ? "check! key already exists in bottles.yml" : "";

  // ---------- YAML ----------
  if (wbId && DB.wbToKey[String(wbId)]) { out.push("# NOTE: WB" + wbId + " is already in bottles.yml as '" + DB.wbToKey[String(wbId)] + "'"); }
  out.push(key + ":" + (keyComment ? " # " + keyComment : ""));
  L(1, "production");
  L(2, "vintage", vintage);
  L(2, "producer", producer, prodComment);
  L(1, "maturation");
  L(2, "age", age, ageComment);
  L(2, "cask", F["Cask Type"] || null, F["Casknumber"] ? "cask no. " + F["Casknumber"] : "");
  L(1, "bottling");
  L(2, "bottler", bottler, botComment);
  L(2, "batching", batching);
  L(2, "abv", abv);
  L(2, "outturn", outturn);
  L(2, "natural_color", natural);
  L(2, "unchillfiltered", ucf);
  L(2, "bottling_date", bottled);
  L(2, "size", size, sizeComment);
  L(1, "marketing");
  L(2, "series", F["Bottling series"] || null);
  L(2, "name", null);
  L(2, "released", bottled, bottled ? "check! (= bottling year)" : "");
  L(2, "rrp");
  L(3, "amount", null);
  L(3, "currency", "EUR");
  L(1, "meta");
  L(2, "whiskybase_id", wbId);
  L(2, "image");
  L(3, "url", imgUrl);
  L(3, "source", "whiskybase");
  if (newProducer) {
    out.push("", "# New producer for producers.yml:", "# " + newProducer.id + ":", "#   name: " + yv(newProducer.name), "#   kind: distillery", "#   category:", "#   class: " + yv(F["Category"] || ""), "#   region:", "#   country:");
  }
  if (newBottler) {
    out.push("", "# New bottler for bottlers.yml (or, if it exists under another name, add the wb_code line to it):", "# " + newBottler.id + ":", "#   name: " + yv(newBottler.name), "#   wb_code: " + yv(bAbbr), "#   kind: bottler", "#   country:");
  }
  var text = out.join("\n") + "\n";

  // ---------- panel ----------
  var old = document.getElementById("dd-wb-panel");
  if (old) { old.remove(); }
  var p = document.createElement("div");
  p.id = "dd-wb-panel";
  p.style.cssText = "position:fixed;top:12px;right:12px;z-index:2147483647;width:580px;max-width:95vw;background:#fff;color:#111;border:2px solid #34C1F0;border-radius:8px;padding:10px;box-shadow:0 4px 20px rgba(0,0,0,.35);font:13px/1.4 sans-serif;text-align:left;";
  var h = document.createElement("div");
  h.textContent = "DuckDrams → bottles.yml";
  h.style.cssText = "font-weight:bold;margin-bottom:6px;";
  var ta = document.createElement("textarea");
  ta.value = text;
  ta.spellcheck = false;
  ta.style.cssText = "width:100%;height:60vh;font:12px/1.35 monospace;box-sizing:border-box;white-space:pre;overflow:auto;color:#111;background:#fafafa;";
  var st = document.createElement("span");
  st.style.cssText = "margin-left:8px;";
  function fallback() {
    ta.focus();
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    st.textContent = ok ? "Copied ✓" : "Press Ctrl+C to copy";
  }
  function copy() {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(ta.value).then(function () { st.textContent = "Copied ✓"; }, fallback);
    } else {
      fallback();
    }
  }
  function btn(label, fn) {
    var b = document.createElement("button");
    b.textContent = label;
    b.style.cssText = "margin-top:6px;margin-right:6px;padding:4px 10px;cursor:pointer;";
    b.onclick = fn;
    return b;
  }
  // Same as wb_save_bookmarklet.js: download the page (minus this panel) as <wb_id>.html.
  function saveHtml() {
    if (!wbId) { st.textContent = "No WB id found"; return; }
    var root = document.documentElement.cloneNode(true);
    var mine = root.querySelector("#dd-wb-panel");
    if (mine) { mine.remove(); }
    var blob = new Blob(["<!DOCTYPE html>\n" + root.outerHTML], { type: "text/html" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = wbId + ".html";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 10000);
    st.textContent = "Saved " + wbId + ".html";
  }
  p.appendChild(h);
  p.appendChild(ta);
  p.appendChild(btn("Copy", copy));
  p.appendChild(btn("Save HTML", saveHtml));
  p.appendChild(btn("Close", function () { p.remove(); }));
  p.appendChild(st);
  document.body.appendChild(p);
  copy();
})();
