"""Helpers for porting posts from the old WordPress blog (duckdrams.com).

Usage (whisky env python, any cwd):

  old_blog.py fetch <placeholder post path | old slug>... [--refresh]
      Fetches the old post through the WordPress REST API (cached in
      agents/port_cache/<slug>.json) and writes a "port sheet"
      agents/port_cache/<slug>.port.md: metadata, header image, internal links
      mapped to new posts, and the body converted to Markdown, split into
      prose and review blocks with the spec fields pulled out. The sheet is the
      input for the agent that does the actual port (see agents/PORTER.md).

  old_blog.py status
      Lists every old-blog post and the state of its counterpart in _posts/
      (ported / placeholder / missing). Writes agents/port_cache/status.md.

  old_blog.py wb-links
      For every post that isn't ported yet: collects its Whiskybase links and writes
      them as Windows shortcuts (.url) to agents/port_cache/wb_links/batch_NN/, for the
      owner to save the pages; open_batch_NN.bat opens a whole batch in Edge. Bottles that already have
      a saved page or an entry in bottles.yml are left out, so rerunning it lists
      only what is still missing (it replaces the old shortcuts).

Only reads from duckdrams.com; never touches _data/ or _posts/.
"""
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "agents" / "port_cache"
WB_HTML = CACHE / "wb_html"  # saved WB pages not used yet; moved to pull_info/html_done/ after the port
POSTS = ROOT / "_posts"
API = "https://duckdrams.com/wp-json/wp/v2/"
UA = {"User-Agent": "Mozilla/5.0 (duckdrams porter)"}
OLD_POST_RE = re.compile(r"https?://(?:www\.)?duckdrams\.com/(\d{4})/(\d{2})/(\d{2})/([^/?#]+)/?")
WB_RE = re.compile(r"whiskybase\.com/whiskies/whisky/(\d+)")
UPLOAD_RE = re.compile(r"(?:i\d\.wp\.com/)?duckdrams\.com/wp-content/uploads/(\d{4}/\d{2}/[^?\"'\s]+)")
SCORE_BAR_RE = re.compile(r"bar\d*_(\d(?:\.\d+)?)")  # bar2_3.5.png = score 3.5 (multidim-2025)
SPEC_RE = re.compile(r"^\s*([A-Z][A-Za-z &/]+?):\s*(.*)$")
PLACEHOLDER_MARK = "will soon be ported from the old blog"
DOTS = "· · ·"  # WP "dots" separator; the old theme used it to close a review block


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8")), dict(r.headers)


# ---------------------------------------------------------------- new-site lookup

def new_post_index():
    """old slug -> (filename stem, is_placeholder) for everything in _posts/.

    Placeholders carry the old URL, which gives the old slug exactly. Otherwise
    the new filename slug is used, plus a "@<date>" key for a unique-date fallback
    (old slugs and new filenames differ for ~15 posts)."""
    idx, by_date = {}, {}
    for p in POSTS.glob("*.md"):
        m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)\.md$", p.name)
        if not m:
            continue
        txt = p.read_text(encoding="utf-8")
        ph = PLACEHOLDER_MARK in txt
        idx[m.group(2)] = (p.stem, ph)
        if ph:
            u = OLD_POST_RE.search(txt)
            if u:
                idx[u.group(4)] = (p.stem, ph)
        by_date.setdefault(m.group(1), []).append((p.stem, ph))
    for d, lst in by_date.items():
        if len(lst) == 1:
            idx["@" + d] = lst[0]
    return idx


def wb_pages():
    """WB id -> saved Whiskybase page . Any filename.

    Pages waiting to be used are in port_cache/wb_html/ (wins); used ones in pull_info/html_done/.
    Strays in port_cache/, agents/ and pull_info/ are found too, with a note."""
    sys.path.insert(0, str(ROOT / "pull_info"))
    from pull_info import wb_id_of
    pages = {}
    home = (ROOT / "pull_info" / "html_done", WB_HTML)
    for d in (ROOT / "pull_info", ROOT / "agents", CACHE) + home:  # later wins
        for p in d.glob("*.html"):
            try:
                i = wb_id_of(str(p))
            except Exception:
                i = None
            if i:
                pages[i] = p
                if d not in home:
                    print(f"note: WB page {p.relative_to(ROOT)} should be in agents/port_cache/wb_html/", file=sys.stderr)
    return pages


def _norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"^the\s+", "", s.strip())
    return re.sub(r"[^a-z0-9]+", "", s)


def wb_bottle(path, wb_id):
    """Parse a saved WB page with pull_info and map producer/bottler names to our ids."""
    import yaml
    from pull_info import parse_whiskybase_html
    b = parse_whiskybase_html(str(path), wb_id, keep_raw=True)[wb_id]
    raw = b.pop("_wb", {})
    notes = []
    prods = yaml.safe_load((ROOT / "_data" / "producers.yml").read_text(encoding="utf-8")) or {}
    bots = yaml.safe_load((ROOT / "_data" / "bottlers.yml").read_text(encoding="utf-8")) or {}
    pname = b["production"]["producer"]
    hits = [k for k, v in prods.items() if _norm(k) == _norm(pname) or _norm((v or {}).get("name")) == _norm(pname)] if _norm(pname) else []
    if hits:
        b["production"]["producer"] = hits[0]
    else:
        notes.append(f"producer {pname!r} not in producers.yml")
    braw = raw.get("Bottler", "")
    bname = b["bottling"]["bottler"]
    code = re.search(r"\(([^)]+)\)\s*$", braw)
    if _norm(bname) == "distillerybottling":
        b["bottling"]["bottler"] = None
    else:
        def codes(v):
            c = (v or {}).get("wb_code") or []
            return [_norm(x) for x in (c if isinstance(c, list) else [c])]
        hits = [k for k, v in bots.items()
                if _norm((v or {}).get("name")) == _norm(bname) or _norm(k) == _norm(bname)
                or (code and _norm(code.group(1)) in codes(v))]
        if hits:
            b["bottling"]["bottler"] = hits[0]
        else:
            notes.append(f"bottler {braw!r} not in bottlers.yml")
    return b, raw, notes


# Old slug -> new filename stem, for ported posts that neither slug nor date can match
# (three posts on 2023-03-23, renamed to shorter slugs when ported).
ALIASES = {
    "goodbye-to-a-well-aged-friend-linkwood-24yo": "2023-03-23-goodbye-to-a-well-aged-friend",
    "ben-nevis-bottle-kill": "2023-03-23-ben-nevis-bottle-kills",
    "trio-of-old-grain-north-of-scotland-46yo-cameronbridge-39yo-blended-grain-45yo": "2023-03-23-trio-of-old-grains",
    "whos-that-whiskemon": "2023-05-23-whos-that-whisk-mon",
    "a": "2023-05-23-a-starts-the-alphabet",
}


def lookup(idx, slug, date):
    """-> (stem, is_placeholder, how) or None."""
    if slug in ALIASES:
        new_slug = ALIASES[slug][11:]
        if new_slug in idx:
            return idx[new_slug] + ("alias",)
    if slug in idx:
        return idx[slug] + ("slug",)
    if "@" + date in idx:
        return idx["@" + date] + ("date",)
    return None


def data_index():
    """WB id -> bottle keys, and the set of review keys (cheap regex scan, no YAML round trip)."""
    wb = {}
    key = None
    for line in (ROOT / "_data" / "bottles.yml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9][^\s:]*):", line)
        if m:
            key = m.group(1)
        m = re.match(r"^\s+whiskybase_id:\s*(\d+)", line)
        if m and key:
            wb.setdefault(m.group(1), []).append(key)
    reviews = set()
    for f in ("reviews.yml", "reviews_draft.yml"):
        for line in (ROOT / "_data" / f).read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([A-Za-z0-9][^\s:]*):", line)
            if m:
                reviews.add(m.group(1))
    return wb, reviews


# ---------------------------------------------------------------- html -> markdown

def original_upload(url):
    """Strip the i0.wp.com proxy and size params: -> (original url, filename)."""
    m = UPLOAD_RE.search(url or "")
    if not m:
        return url, None
    path = m.group(1)
    return "https://duckdrams.com/wp-content/uploads/" + path, path.rsplit("/", 1)[-1]


def inline_md(node, links):
    out = []
    for c in node.children:
        if isinstance(c, NavigableString):
            out.append(str(c))
        elif c.name == "br":
            out.append("\n")
        elif c.name in ("strong", "b"):
            t = inline_md(c, links).strip()
            out.append(f"**{t}**" if t else "")
        elif c.name in ("em", "i"):
            t = inline_md(c, links).strip()
            out.append(f"*{t}*" if t else "")
        elif c.name == "a":
            href = c.get("href", "")
            links.append(href)
            out.append(f"[{inline_md(c, links).strip()}]({href})")
        elif c.name == "img":
            out.append(img_md(c))
        else:
            out.append(inline_md(c, links))
    return "".join(out)


def img_md(img):
    src = img.get("data-orig-file") or img.get("src", "")
    orig, fname = original_upload(src)
    bar = SCORE_BAR_RE.match(fname or src.rsplit("/", 1)[-1])
    if bar:  # multidim-2025 score bar: keep it inline as text, next to its label
        return f"[SCORE BAR {bar.group(1)}]"
    size = img.get("data-orig-size", "")
    return f"![{img.get('alt', '')}]({orig})" + (f" <!-- file: {fname} {size} -->" if fname else "")


def blocks_md(node, links, out):
    """Walk block-level elements; append Markdown paragraphs to out."""
    for c in node.children:
        if isinstance(c, NavigableString):
            if c.strip():
                out.append(c.strip())
            continue
        if not isinstance(c, Tag):
            continue
        cls = " ".join(c.get("class", []))
        if c.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            lvl = int(c.name[1])
            out.append("#" * lvl + " " + inline_md(c, links).strip())
        elif c.name == "p":
            t = inline_md(c, links).strip()
            if t:
                out.append(t)
        elif c.name == "hr":
            out.append(DOTS if "is-style-dots" in cls else "---")
        elif c.name == "figure" and "wp-block-gallery" in cls:
            out.append("<!-- GALLERY start -->")
            for img in c.find_all("img"):
                out.append(img_md(img))
            for cap in c.find_all("figcaption"):
                out.append("*caption:* " + inline_md(cap, links).strip())
            out.append("<!-- GALLERY end -->")
        elif c.name == "figure" and c.find("table"):  # keep the cell labels next to any images
            blocks_md(c, links, out)
        elif c.name == "figure":
            for img in c.find_all("img"):
                out.append(img_md(img))
            cap = c.find("figcaption")
            if cap:
                out.append("*caption:* " + inline_md(cap, links).strip())
            if not c.find("img"):
                blocks_md(c, links, out)
        elif c.name == "img":
            out.append(img_md(c))
        elif c.name in ("ul", "ol"):
            for i, li in enumerate(c.find_all("li", recursive=False), 1):
                bullet = f"{i}." if c.name == "ol" else "-"
                out.append(f"{bullet} " + inline_md(li, links).strip())
        elif c.name == "blockquote":
            inner = []
            blocks_md(c, links, inner)
            out.append("\n".join("> " + l for l in "\n\n".join(inner).splitlines()))
        elif c.name == "table":
            for tr in c.find_all("tr"):
                out.append("| " + " | ".join(inline_md(td, links).strip() for td in tr.find_all(["td", "th"])) + " |")
        elif "wp-block-spacer" in cls:
            continue
        elif c.name in ("iframe", "video", "embed"):
            out.append(f"<!-- EMBED {c.name}: {c.get('src', '')} -->")
        else:  # div, group, columns, column, ...
            blocks_md(c, links, out)


def clean(paras):
    """Drop separator runs and normalise whitespace."""
    res = []
    for p in paras:
        p = re.sub(r"[ \t ]+", " ", p).strip()
        p = re.sub(r" *\n *", "\n", p)
        if p in ("---", DOTS) and (not res or res[-1] in ("---", DOTS)):
            if p == DOTS and res:
                res[-1] = DOTS  # dots win over a plain rule
            continue
        res.append(p)
    while res and res[-1] in ("---", DOTS):
        res.pop()
    while res and res[0] in ("---", DOTS):
        res.pop(0)
    return res


# ---------------------------------------------------------------- port sheet

def split_sections(paras):
    """Split at H2 headings. Sections whose content has spec lines/WB links are review blocks."""
    sections, cur = [], {"heading": None, "paras": []}
    for p in paras:
        if p.startswith("## "):
            sections.append(cur)
            cur = {"heading": p[3:], "paras": []}
        elif p == DOTS:
            if cur["heading"] and cur["paras"]:  # end of a headed block
                sections.append(cur)
                cur = {"heading": None, "paras": []}
        else:
            cur["paras"].append(p)
    sections.append(cur)
    sections = [s for s in sections if s["heading"] or s["paras"]]
    for s in sections:
        txt = "\n".join(s["paras"])
        s["is_review"] = bool(s["heading"]) and bool(WB_RE.search(txt) or re.search(r"\*\*(Alcohol|ABV|Type)\b", txt))
    return sections


def review_fields(sec):
    specs, wb_ids, imgs, rest = {}, [], [], []
    for p in sec["paras"]:
        wb_ids += WB_RE.findall(p)
        if p.startswith("!["):
            imgs.append(p)
            continue
        if p == "---":
            continue
        lines = p.split("\n")
        spec_lines = [l for l in lines if re.match(r"^\*\*[^*]+:\*\*", l)]
        if spec_lines and len(spec_lines) >= len(lines) - 1:
            for l in lines:
                m = re.match(r"^\*\*([^*]+):\*\*\s*(.*)$", l)
                if m:
                    specs[m.group(1).strip()] = m.group(2).strip()
                else:
                    specs.setdefault("_other", []).append(l)
            continue
        rest.append(p)
    grades = re.findall(r"\*\*([^*]+)\*\*\s*([^\s*\w]+)?", "\n".join(rest))
    return specs, sorted(set(wb_ids)), imgs, rest, grades


def write_sheet(post, slug):
    import yaml
    newidx = new_post_index()
    wb_idx, review_keys = data_index()
    pages = wb_pages()
    links = []
    soup = BeautifulSoup(post["content"]["rendered"], "html.parser")
    paras = []
    blocks_md(soup, links, paras)
    paras = clean([html.unescape(p) for p in paras])
    sections = split_sections(paras)

    terms = post.get("_embedded", {}).get("wp:term", [])
    cats = [t["name"] for grp in terms for t in grp if t.get("taxonomy") == "category"]
    tags = [t["name"] for grp in terms for t in grp if t.get("taxonomy") == "post_tag"]
    media = post.get("_embedded", {}).get("wp:featuredmedia", [{}])
    feat = (media[0] or {}).get("source_url") or post.get("jetpack_featured_media_url")
    feat_url, feat_file = original_upload(feat)

    L = []
    w = L.append
    title = html.unescape(post["title"]["rendered"])
    w(f"# Port sheet: {title}\n")
    w("Generated by `agents/old_blog.py fetch`. Do not edit; regenerate. See `agents/PORTER.md`.\n")
    w(f"- old url: {post['link']}")
    w(f"- date: {post['date']}  (new filename date must match the placeholder)")
    hit = lookup(newidx, slug, post["date"][:10])
    w(f"- slug: `{slug}`  new post: `{hit[0] if hit else 'MISSING'}`" + (" (matched by date only)" if hit and hit[2] == "date" else ""))
    w(f"- old categories: {cats}")
    w(f"- old tags: {tags}")
    w(f"- header image: {feat_url}  -> upload as `{feat_file}` -> https://files.emilmallmin.com/{feat_file}")
    w(f"- excerpt: {html.unescape(BeautifulSoup(post['excerpt']['rendered'], 'html.parser').get_text()).strip()[:200]}")
    w("")

    w("## Links in the post\n")
    seen = set()
    for href in links:
        if href in seen:
            continue
        seen.add(href)
        m = OLD_POST_RE.match(href)
        if m:
            y, mo, d, s = m.groups()
            hit = lookup(newidx, s, f"{y}-{mo}-{d}")
            if hit:
                stem, ph, how = hit
                note = " (target is still a placeholder)" if ph else ""
                note += " (MATCHED BY DATE ONLY: check the title)" if how == "date" else ""
                w(f"- OLD POST {href} -> `{{{{ site.baseurl }}}}{{% post_url {stem} %}}`{note}")
                if stem[:10] != f"{y}-{mo}-{d}":
                    w(f"  - NOTE: date differs from old URL ({y}-{mo}-{d})")
            else:
                w(f"- OLD POST {href} -> NO NEW POST with slug `{s}`; keep old URL")
        elif "duckdrams.com/wp-content" in href:
            w(f"- OLD UPLOAD {href} -> needs R2 upload ({original_upload(href)[1]})")
        elif "duckdrams.com" in href:
            w(f"- OLD SITE {href} -> check by hand")
        else:
            w(f"- external {href}")
    w("")

    w("## Sections\n")
    for i, s in enumerate(sections):
        if s["is_review"]:
            specs, wb_ids, imgs, rest, grades = review_fields(s)
            w(f"### [{i}] REVIEW BLOCK: {s['heading']}\n")
            for wid in wb_ids:
                have = wb_idx.get(wid)
                page = pages.get(wid)
                w(f"- WB id {wid}: " + (f"ALREADY IN bottles.yml as {have}" if have else "not in bottles.yml")
                  + (f"; saved WB page: `{page.relative_to(ROOT)}`" if page else "; no saved WB page"))
                if page and not have:
                    b, raw, notes = wb_bottle(page, wid)
                    w(f"  - WB page fields: {raw}")
                    w("  - pull_info proposal (producer/bottler mapped to ids; WB wins over the post by default, see PORTER §4):")
                    w("    ```yaml")
                    for line in yaml.safe_dump(b, sort_keys=False, allow_unicode=True).splitlines():
                        w("    " + line)
                    w("    ```")
                    for n in notes:
                        w(f"  - NOTE: {n}")
            for k, v in specs.items():
                w(f"- spec `{k}`: {v}")
            for im in imgs:
                w(f"- image: {im}")
            if grades:
                w(f"- grade labels (bold text): {grades}")
            w("\nText:\n")
            for p in rest:
                w(p + "\n")
        else:
            w(f"### [{i}] PROSE" + (f": {s['heading']}" if s["heading"] else "") + "\n")
            for p in s["paras"]:
                w(p + "\n")
    w("## Existing review ids (to avoid collisions)\n")
    w(", ".join(sorted(k for k in review_keys if any(t in k for t in slug.split("-") if len(t) > 3))) or "(none similar)")
    out = CACHE / f"{slug}.port.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def slug_from_arg(arg):
    p = Path(arg)
    if p.suffix == ".md" and p.exists():
        txt = p.read_text(encoding="utf-8")
        m = OLD_POST_RE.search(txt)
        if m:
            return m.group(4)
        return re.sub(r"^\d{4}-\d{2}-\d{2}-", "", p.stem)
    return arg.strip("/").rsplit("/", 1)[-1]


def load_post(slug, refresh=False):
    """The old post as API JSON, downloaded once and cached in port_cache/<slug>.json."""
    CACHE.mkdir(exist_ok=True)
    raw = CACHE / f"{slug}.json"
    if refresh or not raw.exists():
        q = urllib.parse.urlencode({"slug": slug, "_embed": "wp:term,wp:featuredmedia"})
        data, _ = get_json(API + "posts?" + q)
        if not data:
            sys.exit(f"No old post with slug {slug!r}")
        raw.write_text(json.dumps(data[0], ensure_ascii=False, indent=1), encoding="utf-8")
    return json.loads(raw.read_text(encoding="utf-8"))


def cmd_fetch(arg, refresh):
    slug = slug_from_arg(arg)
    print(write_sheet(load_post(slug, refresh), slug))


def list_old_posts():
    """Every old post (date, slug, title, link), oldest first."""
    posts, page = [], 1
    while True:
        data, hdr = get_json(API + f"posts?per_page=100&page={page}&_fields=date,slug,title,link")
        posts += data
        if page >= int(hdr.get("X-WP-TotalPages", hdr.get("x-wp-totalpages", 1))):
            break
        page += 1
    return sorted(posts, key=lambda p: p["date"])


def cmd_status():
    CACHE.mkdir(exist_ok=True)
    newidx = new_post_index()
    rows, counts = [], {}
    for p in list_old_posts():
        s = p["slug"]
        hit = lookup(newidx, s, p["date"][:10])
        if hit:
            state = ("placeholder" if hit[1] else "ported") + f" `{hit[0]}`"
            if hit[2] == "date":
                state += " (by date)"
            if hit[0][:10] != p["date"][:10]:
                state += " (date differs)"
        else:
            state = "MISSING"
        counts[state.split()[0]] = counts.get(state.split()[0], 0) + 1
        rows.append(f"| {p['date'][:10]} | {s} | {html.unescape(p['title']['rendered'])} | {state} |")
    txt = "# Old blog port status\n\n" + str(counts) + "\n\n| date | slug | title | state |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"
    out = CACHE / "status.md"
    out.write_text(txt, encoding="utf-8")
    print(counts)
    print(out)


# ---------------------------------------------------------------- Whiskybase shortcuts

WB_LINKS = CACHE / "wb_links"
BATCH = 15  # Windows Explorer won't open more than 15 selected files at once
# Links that only mention another bottle in passing (checked by hand, 2026-12-30).
MENTIONS = {"220856", "131347", "120390", "150345", "143674", "129394", "185188"}


def link_label(a):
    """Bottle name for a WB link: the H2 above it, or the link text under a generic heading."""
    h = a.find_previous("h2")
    head = h.get_text(" ", strip=True) if h else ""
    return a.get_text(" ", strip=True) if not head or "whisky review" in head.lower() else head


def file_safe(s, n):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:n].strip("-")


def cmd_wb_links():
    newidx = new_post_index()
    have_bottle, _ = data_index()
    have_page = wb_pages()
    todo, mentions, skipped, seen, n_posts = [], [], [], set(), 0
    for p in list_old_posts():
        hit = lookup(newidx, p["slug"], p["date"][:10])
        if hit and not hit[1]:
            continue  # already ported
        n_posts += 1
        soup = BeautifulSoup(load_post(p["slug"])["content"]["rendered"], "html.parser")
        for a in soup.find_all("a", href=True):
            m = WB_RE.search(a["href"])
            if not m:
                if "whiskybase" in a["href"]:
                    print(f"not a bottle link: {p['slug']}: {a['href']}")
                continue
            i = m.group(1)
            if i in seen:
                continue
            seen.add(i)
            if i in have_page or i in have_bottle:
                skipped.append(i)
            elif i in MENTIONS:
                mentions.append((i, p, a.get_text(" ", strip=True)))
            else:
                todo.append((i, p, link_label(a)))
    for old in WB_LINKS.glob("*/*.url"):  # only the shortcuts this script writes
        old.unlink()
    for old in WB_LINKS.glob("open_*.bat"):
        old.unlink()
    for d in WB_LINKS.glob("*"):
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    groups = [(f"batch_{k // BATCH + 1:02d}", todo[k:k + BATCH]) for k in range(0, len(todo), BATCH)]
    if mentions:
        groups.append(("optional_mentions", mentions))
    for name, items in groups:
        d = WB_LINKS / name
        d.mkdir(parents=True, exist_ok=True)
        for n, (i, p, label) in enumerate(items, 1):
            f = d / f"{n:02d}_{p['date'][:10]}_{file_safe(label, 60)}_WB{i}.url"
            f.write_bytes(f"[InternetShortcut]\r\nURL=https://www.whiskybase.com/whiskies/whisky/{i}\r\n".encode())
        # Opening many .url files at once fails (Windows asks per file, then opens only the
        # first), so one .bat per batch hands all the links to Edge in a single command.
        urls = " ".join(f'"https://www.whiskybase.com/whiskies/whisky/{i}"' for i, _, _ in items)
        (WB_LINKS / f"open_{name}.bat").write_bytes(f"@echo off\r\nstart \"\" msedge --new-window {urls}\r\n".encode())
        print(f"{name}: {len(items)}")
    print(f"{n_posts} unported posts, {len(todo)} pages to save, {len(mentions)} optional, "
          f"already have: {', '.join(skipped) or 'none'}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "fetch":
        targets = [a for a in sys.argv[2:] if a != "--refresh"]
        for t in targets:
            cmd_fetch(t, "--refresh" in sys.argv)
    elif len(sys.argv) == 2 and sys.argv[1] == "status":
        cmd_status()
    elif len(sys.argv) == 2 and sys.argv[1] == "wb-links":
        cmd_wb_links()
    else:
        sys.exit(__doc__)
