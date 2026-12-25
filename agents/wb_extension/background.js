// DuckDrams: save WB tabs (Edge/Chrome extension, Manifest V3).
// Clicking the toolbar icon saves every open Whiskybase bottle tab as
// Downloads/duckdrams/<wb_id>.html, the filename pull_info.py / old_blog.py expect.
// The badge shows how many were saved; hover the icon for details.

const SUBFOLDER = "duckdrams";
const TAB_PATTERN = "https://www.whiskybase.com/whiskies/whisky/*";

// Runs inside each tab: returns the page HTML, or null if no bottle details are
// shown (still loading, or a Cloudflare check). Leaves out the bookmarklet's panels.
function grabPage() {
  if (!document.querySelector(".whisky-description dl")) {
    return null;
  }
  const root = document.documentElement.cloneNode(true);
  root.querySelectorAll("#dd-wb-panel, #dd-wb-toast").forEach((el) => el.remove());
  return "<!DOCTYPE html>\n" + root.outerHTML;
}

function wbIdOf(url) {
  const m = /\/whisky\/(\d+)/.exec(new URL(url).pathname);
  return m ? m[1] : null;
}

async function saveTab(tab) {
  const id = wbIdOf(tab.url);
  if (!id) {
    return { id: tab.url, ok: false, why: "no WB id in URL" };
  }
  if (tab.discarded) {
    return { id, ok: false, why: "tab is asleep, click it once and retry" };
  }
  let html;
  try {
    const [res] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: grabPage });
    html = res && res.result;
  } catch (e) {
    return { id, ok: false, why: "could not read tab (" + e.message + ")" };
  }
  if (!html) {
    return { id, ok: false, why: "no bottle details (not loaded, or Cloudflare check)" };
  }
  // Service workers have no URL.createObjectURL, so use a data URL.
  const url = "data:text/html;charset=utf-8," + encodeURIComponent(html);
  const filename = SUBFOLDER + "/" + id + ".html";
  pendingNames.set(url, filename);
  await chrome.downloads.download({ url, filename, conflictAction: "overwrite", saveAs: false });
  return { id, ok: true };
}

// Edge ignores `filename` for data-URL downloads (they come out as "download",
// "download (1)", …), so also set the name when the browser asks for it.
const pendingNames = new Map();
chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
  if (item.byExtensionId !== chrome.runtime.id) {
    return;
  }
  const filename = pendingNames.get(item.url);
  if (filename) {
    pendingNames.delete(item.url);
    suggest({ filename, conflictAction: "overwrite" });
  } else {
    suggest();
  }
});

chrome.action.onClicked.addListener(async () => {
  const tabs = await chrome.tabs.query({ url: TAB_PATTERN });
  const seen = new Set();
  const unique = tabs.filter((t) => {
    const id = wbIdOf(t.url);
    if (seen.has(id)) {
      return false;
    }
    seen.add(id);
    return true;
  });

  const results = [];
  for (const tab of unique) {
    results.push(await saveTab(tab));
  }

  const saved = results.filter((r) => r.ok);
  const failed = results.filter((r) => !r.ok);
  await chrome.action.setBadgeBackgroundColor({ color: failed.length ? "#D9534F" : "#34C1F0" });
  await chrome.action.setBadgeText({ text: failed.length ? saved.length + "/" + results.length : String(saved.length) });
  const lines = [
    "Saved " + saved.length + " of " + results.length + " Whiskybase tab(s) to Downloads/" + SUBFOLDER + "/",
    ...saved.map((r) => "  ✓ " + r.id + ".html"),
    ...failed.map((r) => "  ✗ " + r.id + ": " + r.why),
  ];
  if (!results.length) {
    lines[0] = "No Whiskybase bottle tabs open.";
  }
  await chrome.action.setTitle({ title: lines.join("\n") });
});
