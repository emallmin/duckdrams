#!/usr/bin/env python3
"""Build the DuckDrams Whiskybase bookmarklet.

Reads agents/wb_bookmarklet.js, inserts the current producer/bottler/bottle data
from _data/ (for name -> id matching and duplicate warnings), minifies it, and writes
agents/wb_bookmarklet.html, an install page with a link to drag to the bookmarks bar.

Re-run after adding producers/bottlers/bottles so the matching stays current:
    ~/miniforge3/envs/whisky/bin/python agents/make_bookmarklet.py
"""
import html
import json
from pathlib import Path
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "agents"


def load(name):
    return yaml.safe_load((ROOT / "_data" / f"{name}.yml").read_text(encoding="utf-8")) or {}


producers = load("producers")
bottlers = load("bottlers")
bottles = load("bottles")

# Distilleries first (and blenders before their blender-lines), so a shared name (e.g. "Bunnahabhain") suggests the distillery before its lines.
kind_rank = {"distillery": 0, "line": 1, "blender": 2, "undisclosed": 2, "blender-line": 3}
prod_rows = sorted(
    ([pid, p.get("name"), p.get("kind")] for pid, p in producers.items() if isinstance(p, dict)),
    key=lambda r: kind_rank.get(r[2], 2),
)
data = {
    "producers": [[pid, name] for pid, name, _ in prod_rows],
    # [id, name, [whiskybase codes]]; `wb_code` in bottlers.yml may be a string or a list
    "bottlers": [
        [bid, b.get("name"), [str(c) for c in ([b["wb_code"]] if isinstance(b.get("wb_code"), str) else (b.get("wb_code") or []))]]
        for bid, b in bottlers.items()
        if isinstance(b, dict)
    ],
    "bottleKeys": list(bottles),
    "wbToKey": {
        str(b["meta"]["whiskybase_id"]): k
        for k, b in bottles.items()
        if isinstance(b, dict) and (b.get("meta") or {}).get("whiskybase_id")
    },
}

def build(src):
    """Minify: drop whole-line // comments, join lines (the sources are written to allow this)."""
    lines = [ln.strip() for ln in src.splitlines()]
    js = " ".join(ln for ln in lines if ln and not ln.startswith("//"))
    return "javascript:" + quote(js, safe="~()*!.'")


src = (AGENTS / "wb_bookmarklet.js").read_text(encoding="utf-8")
assert "__DATA__" in src
src = src.replace("__DATA__", json.dumps(data, ensure_ascii=True, separators=(",", ":")))
url = build(src)
save_url = build((AGENTS / "wb_save_bookmarklet.js").read_text(encoding="utf-8"))

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>DuckDrams WB bookmarklet</title>
<style>body{{font:15px/1.5 sans-serif;max-width:760px;margin:2em auto;padding:0 16px}}
a.bm{{display:inline-block;padding:8px 14px;background:#34C1F0;color:#031C25;border-radius:6px;font-weight:bold;text-decoration:none}}
textarea{{width:100%;height:8em;font:11px monospace}}</style></head><body>
<h1>DuckDrams → bottles.yml bookmarklet</h1>
<p>Drag this button to your bookmarks bar: <a class="bm" href="{html.escape(url, quote=True)}">DD → bottles.yml</a></p>
<p>Then open a bottle page on Whiskybase and click the bookmark. A panel shows the
<code>bottles.yml</code> entry and copies it to the clipboard. Lines marked <code># check!</code> need a look.</p>
<p>Built from {len(data['producers'])} producers, {len(data['bottlers'])} bottlers and {len(data['bottleKeys'])} bottles.
Rebuild after adding new ones (<code>agents/make_bookmarklet.py</code>) and replace the bookmark.</p>
<p>The panel's <b>Save HTML</b> button downloads the page as <code>&lt;wb_id&gt;.html</code>.</p>
<p>If dragging doesn't work, create a bookmark manually and paste this as its URL:</p>
<textarea readonly onclick="this.select()">{html.escape(url)}</textarea>

<h2>Save-page bookmarklet</h2>
<p>Drag this one too: <a class="bm" href="{html.escape(save_url, quote=True)}">DD save WB page</a></p>
<p>Click it on a Whiskybase bottle page and the page downloads as <code>&lt;wb_id&gt;.html</code>, with no
panel. Click it once in each tab (a bookmarklet can't reach other tabs). Move the files to
<code>agents/port_cache/wb_html/</code>, or let the browser ask where to save and pick that folder once.
It contains no repo data, so it doesn't need rebuilding.</p>
<textarea readonly onclick="this.select()">{html.escape(save_url)}</textarea>
</body></html>
"""
(AGENTS / "wb_bookmarklet.html").write_text(page, encoding="utf-8")
print(f"Wrote {AGENTS / 'wb_bookmarklet.html'} (bookmarklets: {len(url)} + {len(save_url)} chars)")
