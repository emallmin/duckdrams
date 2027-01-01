# DuckDrams – Maintainer Notes (for agents)

Read this first. It is the shared memory between maintainer-agent sessions.
Update it when you learn something non-obvious; mark things you are unsure of with **(?)**.
Keep a short entry in the changelog (§9) for every work session.

Last updated: 2027-01-01.

---

## 0. Ground rules

- **Never `git commit` or `git push`.** The owner (Emil) does all git operations. Editing, creating, moving files is fine.
- Follow the shell-command style in `/CLAUDE.md` (no leading `cd`, no `VAR=… cmd`, no `$(…)`/loops, no multi-line `python -c`; write scripts to `$TMPDIR`/scratchpad or `agents/` instead). This avoids manual approval prompts.
- Python env: **`~/miniforge3/envs/whisky/bin/python`** (has `pyyaml`, `pandas`, `python-slugify`, `bs4`). The base `python3` has none of these. **If a package is missing, tell the owner — they install it; don't install yourself.**
- You may freely create files in `agents/` (notes, helper scripts, reports).
- `git status` inside the sandbox lists phantom untracked dotfiles (`.bashrc`, `.gitconfig`, `.mcp.json`, `.idea`, …) at the repo root. They're sandbox device mounts, not real files. Ignore them, and never suggest adding them.
- The `_data/*.yml` files are long and hand-edited. Make surgical edits; never reformat, re-sort, or round-trip them through a YAML dumper (comments and `#` placeholders would be lost).

## 1. What the project is

- **DuckDrams**: a personal static blog about whisky (and other spirits): reviews, trip reports, tastings.
- Jekyll site using the **Minimal Mistakes** remote theme (`remote_theme: mmistakes/minimal-mistakes` in `_config.yml`). Layouts (`single`, `home`, `posts`, `categories`, `tags`), `feature_row`, `gallery`, author sidebar, lunr search, etc. come from the theme, which is **not** vendored here. Check the theme docs (mmistakes.github.io/minimal-mistakes) before inventing layout features.
- **Deploy:** owner pushes to GitHub (`origin` = github.com/emallmin/duckdrams); **GitHub builds and deploys** the site. Build/deploy config lives in GitHub's web settings, not in the repo. `_config.yml` sets `url: "http://emilmallmin.com"` and `baseurl: "/duckdrams"` → internal links in Markdown/Liquid must use `{{ site.baseurl }}` or `| relative_url` (a bare `/categories/` would break).
- The owner works from **more than one machine**; expect the working tree to change under you between sessions (re-read files, don't trust old snapshots). After a pull, `git diff <before> <after> --stat` is a quick way to catch up.
- **Build environment = GitHub Pages' `jekyll-build-pages` action** (github-pages gem v232, **Jekyll 3.10**, not 4). It auto-enables extra plugins, notably **`jekyll-optional-front-matter`: every `.md` in the repo is rendered as a page, Liquid included, even without front matter.** A Liquid snippet in a notes file (e.g. `post_url` with a placeholder) **breaks the whole build**. Non-site files are therefore listed under `exclude:` in `_config.yml` (`agents/`, `CLAUDE.md`, `README.md`, `TODO.md`, `pull_info/`, the `.py` scripts…). **When adding any new non-site file or folder, add it to `exclude:`.** In Jekyll 3, `exclude:` replaces the default list instead of merging with it.
- **No local build** yet (no Ruby/Jekyll installed, no `Gemfile`). Making it buildable locally is a possible future task. Until then, Liquid changes can only be verified after deploy — reason carefully about them.
- The old blog lived at `duckdrams.com` (URLs `/YYYY/MM/DD/slug/`). All its posts have been ported here (finished 2026-12-31).

## 2. Directory map

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Shell-command style rules for agents. |
| `_config.yml` | Site config, plugins (feed, seo, include-cache, paginate), author bio. |
| `_data/bottles.yml` | **Bottles** (one entry per bottling tried). |
| `_data/producers.yml` | **Producers**: distilleries, "lines" (sub-brands), blenders, pseudo-producers. |
| `_data/bottlers.yml` | **Independent bottlers**. |
| `_data/categories.yml` | Taxonomy tree (category → class → region, or category → country). Drives the review index. |
| `_data/reviews.yml` | **Reviews** (tasting notes), each pointing at one bottle and one post. ~139 entries. |
| `_data/reviews_draft.yml` | **Staging area** for work-in-progress reviews; entries move to `reviews.yml` when published. Not used by the site. |
| `_data/navigation.yml` | Top nav menu (theme feature). Currently only "All drams" (`/review-index/`) and "All posts" (`/posts/`); Distilleries/Categories/Tags entries are commented out. |
| `_posts/` | Published posts `YYYY-MM-DD-slug.md` (~190). Also contains `make_post.py` and its input list `input.txt`. The legacy placeholders for old-blog posts have all been ported (2026-12-31). |
| `drafts/` | **Staging area** for unpublished posts, filenames prefixed `_` (Jekyll ignores them). Move to `_posts/` (drop the `_`) to publish. Notable files: `_template.md` (post template, see §6), `_old_blog_drafts.md`, `_2025-12-26-test-post.md` (theme-feature test post). |
| `_pages/` | Static pages: `review-index.md` ("All drams"), `old-blog-review-index.md` (static, hand-ported index of the old blog 2023–2025 linking to duckdrams.com), `distillery-index.md`, `posts.md` ("All posts"), `categories.md`, `tags.md`, plus `make_index.py`. Included via `include: ["_pages"]`. |
| `_pages/distilleries/*.md` | One generated page per producer (`/distilleries/<id>/`). |
| `_includes/` | Liquid partials (see §4). |
| `assets/css/main.scss` | Theme import + custom CSS (`.bottle-image` float). |
| `assets/images/` | `duckdrams_logo.png` (current author avatar), `avatar.jpg` (old). Most other images live externally at `files.emilmallmin.com` or `static.whiskybase.com`. |
| `index.html` | Home page (`layout: home`, paginated grid of recent posts; feature row disabled). |
| `clynliehs_initial.txt` | Loose notes file in repo root (owner's; leave alone). |
| `distilleries.py` | Generates `_pages/distilleries/<producer-id>.md` for every producer. |
| `validate.py` | Small checker: lists reviews with an empty `post:`. |
| `pull_info/` | Whiskybase scraper (see §5). |
| `TODO.md` | Owner's todo list. |
| `agents/` | Agent notes (this file, `PORTER.md`) and helper scripts (`check_refs.py`, `old_blog.py`, `merge_port.py` (merges subagent port proposals into `_data/`, PORTER §7), bookmarklet). |
| `agents/port_cache/` | Output of `old_blog.py`: raw old-blog JSON, port sheets, `status.md`; `wb_html/`: WB pages saved by the owner and not used yet (**always look for WB pages here**; moved to `pull_info/html_done/` once used); `wb_links/`: shortcuts to WB pages (`old_blog.py wb-links`); and `r2_upload/`: images waiting for the owner to upload to R2, copied there by `agents/collect_images.py` (PORTER §2). Git-ignored; regenerable except `wb_html/`, which the owner saved by hand. |
| `old_blog_media/` | The old blog's image archive (1.3 GB), `YYYY/MM/<file>` as in the old upload URLs. Read-only source for ports. Git-ignored and excluded from the build. |

## 3. Data model

Relationships: **review → bottle → producer (→ `parent` producer, for lines, blender-lines and regional undisclosed)**, and **bottle → bottler**; **review → post** (by slug).

### 3.1 `bottles.yml`

Key = bottle id. Loose convention: **`<distillery>-<age or vintage>-<bottler-abbrev>`** (e.g. `glen-keith-29-mmd`); sometimes a name or series instead (`sideburn-35-pst`, `classic-of-islay-2024`). Schema:

```yaml
bottle-id:
  production:   { vintage, producer, cru?, peated? }  # producer = key in producers.yml; cru = Cognac cru (rare)
                                               # peated = yes/no, only when it differs from the producer (§3.2)
  maturation:   { age, cask }                  # age empty => "NAS"
  bottling:     { bottler, batching, abv, outturn, natural_color, unchillfiltered, bottling_date, size }
                                               # bottler = key in bottlers.yml; EMPTY = official/distillery bottling
  marketing:    { series, name, released, rrp: { amount, currency }, undisclosed? }
  meta:         { whiskybase_id, image: { url, source } }   # source: whiskybase | self
```

- Value conventions (owner, 2026-12-25): `batching:` is `single-cask`, `small-batch` or empty (hyphens, not underscores); `size:` is an integer in ml (`700`, `30` for samples), no unit; reviews use `market_context.estimated_price`, never `price`. `pull_info.py` and the bookmarklet emit these spellings.
- **`undisclosed: yes`** (under `marketing`) = the label doesn't name the distillery: every bottle with an `undisclosed-*` producer, and every bottle whose distillery we know or infer although it's sold under a pseudonym (Cataibh, Park Life, Fiddichside, Williamson). The owner gives the **real distillery as producer** whenever it's known with enough certainty (the bottler's clues, a known alias, word of mouth) and keeps `undisclosed: yes` alongside; `undisclosed-*` producers are only for when it isn't (owner, 2026-12-26). Not displayed yet. Leave it out otherwise.
- **`bottler:` empty means official bottling.** Keep it that way (no `distillery-bottling` pseudo-bottler for now). A value like `Distillery Bottling` is a Whiskybase-import artifact → blank it. Likewise display names (`Signatory Vintage`, `Douglas Laing`, `Caskhound`) are import artifacts → map to the bottler id. New bottles keep arriving with these; run `agents/check_refs.py` after every pull.
- Bottler abbreviations in ids: `sv` Signatory Vintage, `mmd`/`mm` Murray McDavid, `pst` Thompson Bros, `tbwc` That Boutique-y, `mom` Master of Malt, `bbr` Berry Bros, `bwh` Brühler Whiskyhaus, `twj` The Whisky Jury, `nss` North Star, `eld` Elixir, `ch`/`chwh` Chorlton, `ca` Cadenhead's, `gm` G&M, `dl` Douglas Laing, `hl` Hunter Laing, `ad` Adelphi, `je` James Eadie, `dt` Duncan Taylor, `jw` Jack Wiebers, `wm` Wilson & Morgan, `mos` Malts of Scotland, `am` Asta Morris. Official Diageo Special Releases: `-sr<year>`.

### 3.2 `producers.yml`

Key = producer id. `kind` is one of:
- `distillery` – has `category`, `class`, `region`, `country`, `status` (active/closed), `peated`, optional `owner`, `founded`, `style`.
- `line` – a sub-brand/style of a distillery (e.g. `ledaig` → `tobermory`), or a distillery's whisky of another class (`teeling-single-grain`). Has `parent: <distillery id>`. Index: "Tobermory: Ledaig", without the prefix when the line's name starts with the parent's. Only make a line for a real brand or class; a one-off peated/unpeated bottling gets `peated:` on the bottle instead.
- `blender` – a company making blends (e.g. `compass-box`, `johnnie-walker`, `tbwc`). One that makes a single class carries `class` itself (`meadowside-blend`).
- `blender-line` – one class of blend from a `blender` (`tbwc-blended-grain` → `tbwc`). Has `parent: <blender id>` and its own `class` (and `category`/`country` if the blender works in several). Index: its own short name, never prefixed ("TBWC Blended Grain").
- `undisclosed` – pseudo-producer. Scotch single malts: `undisclosed-single-malt` (region unknown, `region: Undisclosed`, own index heading) is the parent of `undisclosed-speyside`, `-lowlands`, `-islay`, `-highlands`, `-islands`, `-campbeltown`. Index: own name, no prefix. The parent's page lists all of them.

**Inheritance** (since 2026-12-26): any producer with `parent:` inherits the fields it leaves empty (category/class/region/country/peated) from the parent, **one level only**. `parent:` replaced the old `distillery:` field; `check_refs.py` flags leftovers and wrong parent kinds. A parent's page also lists its children's reviews. The logic lives in `review.html`, `category-class-country-region.html`, `reviews-from-distillery.html` and `make_index.py`.

**Peat status**: bottle `production.peated` → producer `peated` → parent `peated`; the first non-empty one wins. A producer's value describes its *usual* make (`tobermory: no`, `ledaig: yes`, `undisclosed-islay: yes`). Empty = not known or no usual style (e.g. `ardnamurchan`, `raasay`, and `jura`, blank by the owner's choice: some peated spirit in the core range since 2018), and `review.html` then shows no "Style". A producer's `style:` text is shown instead of Peated/Unpeated, unless the bottle has its own `peated:`.

- Compass Box *single malts* keep the distillery as producer, with `bottler: compass-box` (owner, 2026-12-25).
- **New make** isn't whisky: give it a `line` of the distillery with the same `name`, `category: Other`, `class: Spirit Drink`, `style: New make` (`lindores-new-make`; owner, 2026-12-30).
- `producers.yml` has no section comments any more (the old ones were outdated); entries are in no particular order.

The `category`/`class`/`region`/`country` **strings must match `categories.yml` exactly** or the review silently falls out of the index. `status: closed` (any case) shows a 💀 in the review header.

### 3.3 `bottlers.yml`

Key = bottler id → `{ name, wb_code?, kind: bottler, status, country }`. `wb_code` is Whiskybase's short code for the bottler, the part in parentheses of e.g. "Phil & Simon Thompson (PST)". It can be a string or a list, and is used only by the bookmarklet to match bottlers whose WB name differs from `name`. Codes are case as on WB (`ChWh`, `GlMo`, `MoM`, `Lb`, …); matching ignores case. All entries must be top-level (watch indentation). Bottlers will eventually get their own pages (future task); currently `distillery-index.md` links them to non-existent `/distilleries/<bottler-id>/` pages.

**`emil`** ("Emil's home blend") is a pseudo-bottler for the owner's own vattings. Such a bottle has no WB id or image, lists its components in a comment above the entry, and takes the youngest component's age; an empty `abv` is left out of the review header. Example: `ledaig-10-emil`.

### 3.4 `categories.yml`

List of `type: category` items; each has `items` of `type: class` (Scotch, Irish, Eau-de-vie, Other) or `type: country` (`World Whisky`, spelled so since 2026-12-25; anchor `#world-whisky`). Scotch Single Malt further has `type: region` sub-items (the last one, `Undisclosed`, isn't a real region). Order here = order in the review index.

### 3.5 `reviews.yml`

Key = review id (often equal to the bottle id; a suffix like `-2023`/`-2025` is added when the same bottle is reviewed more than once). Schema:

```yaml
review-id:
  bottle: <bottle id>
  date: YYYY-MM-DD
  post: <post slug>          # filename of _posts/YYYY-MM-DD-<slug>.md without the date
  market_context: { availability, estimated_price: { amount, currency } }   # some old ones use `price:` instead
  sample_context: { desc, blind }
  review:
    intro, nosing, sipping   # folded strings (>)
    comments                 # string, OR { before_reveal, after_reveal } when blind: yes
    grade: { system, ... }   # see below
```

**Grading systems** (`review.grade.system`). **Only `three-tier-2026` is current; every other system is "legacy".** Legacy grade data is kept in the YAML for the owner's reference and is mostly **not displayed** (do not convert or delete it). The one legacy signal that *is* shown is the **heart ❤️ (Personal Favourite)**, the only judgement defined consistently across all old systems.

| system | fields | count |
|---|---|---|
| `three-tier-2026` | `score` (`⁎`, `⁎⁎`, `⁎⁎⁎`, or empty = no award), opt. `wb_score` | ~112 (current) |
| `stoplight-2024` | `mark` (may be `❤️`), `deliciousness`, `fun_factor`, `value`, `punchline` | ~25 |
| `original-2023` | `score` (emoji label), `heart`, `wb_score`, `punchline`, opt. `qualities` | ~24 |
| `onlyheart-2025` | `heart`, opt. `mark` (⭐) | ~14 |
| `categorical-2023`, `categorical-2023-10`, `march-2024` | `score` (emoji label) | |
| `multidim-2025` | `nose_/sip_deliciousness`, `nose_/sip_fun_factor`, opt. `heart`, `overall` (only `port-charlotte-pc7-pc8-pc9`); numbers not displayed, on purpose | ~25 |
| `Legacy` | `score` | 8 |

**How grades are displayed** (as of the 2026-12 merge):
- `review.html`: after the comments, for `three-tier-2026` with a non-empty `score`, a big centered "Award" with the stars plus an ⓘ tooltip (`star-box.html`) explaining the tiers: ⁎ Conditional greatness, ⁎⁎ Absolute excellence, ⁎⁎⁎ Transcendental. If `grade.heart` is truthy or `grade.mark` is `❤️`/`❤️ Personal Favourite`, a big ♥ "Award" with tooltip `heart-box.html` ("Legacy system").
- Index (`make_index.py`): appends ` ⁎`/` ⁎⁎`/` ⁎⁎⁎` for three-tier reviews; a grey ` ♥` for hearted legacy reviews. The old `[legacy]` tag is gone.
- Most three-tier reviews have an empty score = tasted, no award. That's normal.
- Tooltip CSS: `.score-box` / `.score-box-text` in `assets/css/main.scss`.

### 3.6 YAML gotchas (important!)

- The owner uses `#` as a "to fill in" placeholder (`name: #`, `amount: ###`). In YAML `#` starts a comment, so these values are **null**. Intentional; don't "fix" them into strings.
- Booleans appear as `yes`/`no`/`true`/`false` interchangeably (PyYAML reads `yes`/`no` as bool).
- Inline comments are used as notes (`kilchoman-8: #bruhler 3`). Preserve them.
- A literal `#` inside a value must be escaped/quoted (see `"Blended Grain \#1 Batch 3"`).

## 4. Liquid includes (`_includes/`)

| File | Role |
|---|---|
| `review.html` | **Main review renderer.** Used in posts as `{% include review.html id="<review-id>" %}`. Renders header (producer, name, age/NAS, vintage, ABV, bottler), Whiskybase-linked bottle image, grey info line (category/class/region, cask, style/peated, integrity, availability, sample), then intro/nosing/sipping/comments (blind: "Comments before reveal" + optional "after reveal"), then the award (see §3.5). `<h2 id="<review-id>">` gives each review an anchor. An unknown id renders "Review not found: <id>". |
| `star-box.html`, `heart-box.html` | ⓘ hover/focus tooltips explaining the three-tier stars and the legacy heart. |
| `review-href.html` | Returns the URL of the post containing a review (`site.posts` matched by `slug` == `review.post`) + `#<review-id>`. Used by the index so entries jump to the review header in its post. |
| `review-string.html` | One-line review label (Liquid version; superseded by `make_index.py`, unused). Has had heart/score logic added but still refers to undefined `review` instead of `_review`. |
| `category-class-country-region.html` | Resolves category/class/country/region for a review incl. inheritance from `parent`; returns a `^`-joined string. |
| `review-index.html`, `review-index-toc.md` | **Generated** by `make_index.py` (the index, and its table of contents with review counts); included by `_pages/review-index.md`. Do not hand-edit; regenerate. |
| `reviews-from-distillery.html` | Lists all reviews for a producer id, including reviews of producers whose `parent` it is; used by `_pages/distilleries/*.md`. |
| `legacy.html` | Grey note "post from the old blog using a legacy scoring system". |

## 5. Scripts & workflows

All work from any cwd unless noted; use the `whisky` env python.

- **Regenerate the review index**: `~/miniforge3/envs/whisky/bin/python _pages/make_index.py` → writes **`_includes/review-index.html` directly** (since 2026-12-22). Groups by `categories.yml`, sorts by distillery (or blender), then the distillery's own reviews before its lines (alphabetical), then age; `<br>` between producers and between lines; lines shown as `Distillery: Line` (§3.2), hrefs via `review-href.html`, a ◼️ after blind tastings (`sample_context.blind`), then stars/heart as in §3.5. Regenerate after any change to reviews/bottles/producers that affects the index, **and after every merge** — git can't merge this generated file sensibly (the 2026-12 merge produced a duplicated Speyside block).
  - Heading ids are slugs of the names; a repeated name gets its parent's slug as prefix (`irish-whiskey-single-malt`, `irish-whiskey-single-grain`). The TOC (`_includes/review-index-toc.md`) is generated too since 2026-12-30, with a "Total reviews" line on top and the number of reviews after each name; it follows the order and names in `categories.yml`.
  - `UNPUBLISHED_POSTS` in the script lists posts still in `drafts/` whose reviews are left out of the index and counts. An entry has no effect once the post is in `_posts/`.
  - Blenders and undisclosed producers come after the distilleries in their section, grouped by name.
- **Check data integrity**: `~/miniforge3/envs/whisky/bin/python agents/check_refs.py` — checks duplicate keys at any level in all `_data` YAML files incl. `reviews_draft.yml` (with line numbers), that each review's resolved category/class/country/region matches `categories.yml` (i.e. the review lands in the index), review→bottle/post, bottle→producer/bottler, producer `kind`/`parent`/`peated` values, malformed/odd bottler entries, and `review.html` includes in `_posts/` pointing at unknown review ids. Run after data edits and pulls. Some hits are expected work-in-progress (reviews still in `reviews_draft.yml`, posts not yet published).
- **Distillery pages**: `~/miniforge3/envs/whisky/bin/python distilleries.py` writes `_pages/distilleries/<id>.md` for every producer (overwrites; pure template output). Paths resolve from the script's location since 2026-12-23, so it runs from any cwd. Run it after adding producers.
- **Legacy placeholder posts**: `_posts/make_post.py` reads `_posts/input.txt` (lines `YYYY-MM-DD "Title"`) and writes placeholder posts linking to the old blog.
- **Whiskybase bookmarklet** (preferred way to make new bottle entries, added 2026-12-23): `agents/wb_bookmarklet.js` (source) → `agents/make_bookmarklet.py` (inserts producer/bottler names, bottle keys and WB ids from `_data/`, minifies) → `agents/wb_bookmarklet.html` (install page with a draggable link; open from Windows at `\\wsl.localhost\Ubuntu-20.04\home\mallmin\private\duckdrams\agents\wb_bookmarklet.html`). Clicking it on a WB bottle page shows a `bottles.yml` entry in a panel and copies it: key `<producer>-<age|vintage>-<WB bottler abbrev>`, names mapped to ids, `Distillery Bottling` → empty, icons → `natural_color`/`unchillfiltered`/`single_cask`, `# check!` comments where unsure, a warning if the WB id or key already exists, and commented skeletons for new producers/bottlers. **Rebuild after data changes** (the matching tables are baked in) and replace the bookmark. Source rules for the minifier: whole-line `//` comments only, and every statement ends with `;`. No JS runtime exists in the dev env, so test by opening a saved page from `pull_info/html_done/` in a browser and clicking the bookmark. Bottler matching order: WB name = `bottlers.yml` `name` (case/accents/"The" ignored) → WB code = `wb_code` → slug of WB name = bottler id; otherwise it proposes a new bottler (skeleton includes `wb_code`). The owner does **not** want the bookmarklet to get file-system access (it would be granted to whiskybase.com), so output stays panel + clipboard + ordinary browser downloads.
- **Saving WB pages for ports** (2026-12-25): second bookmarklet `agents/wb_save_bookmarklet.js` ("DD save WB page", built onto the same install page by `make_bookmarklet.py`; no repo data, so no rebuild needed). It downloads the current DOM (minus the DD panel) as `<wb_id>.html`, which `pull_info.py` parses like a Ctrl+S "HTML only" file. The main panel has the same thing as a **Save HTML** button. A bookmarklet can only touch its own tab. For *all* open tabs there is the **Edge extension `agents/wb_extension/`** (Manifest V3, loaded unpacked via `edge://extensions` → Developer mode → Load unpacked; owner uses Edge). Its toolbar icon saves every open `whiskybase.com/whiskies/whisky/<id>` tab as `Downloads/duckdrams/<id>.html` (same DOM serialisation, overwrites, dedupes ids). The badge shows saved / total, and hovering the icon lists failures (sleeping tabs, pages with no bottle details). Permissions: whiskybase.com only, scripting, downloads. The extension API can only write inside Downloads; the owner moves the files to `agents/port_cache/wb_html/`. After code changes the owner clicks reload on the extension card. Edge quirks (2026-12-25): it ignored `filename` for data-URL downloads (files came out as "download (n)"), so the extension also sets the name in `downloads.onDeterminingFilename` **(?) fix not yet confirmed**; and Edge's "Ask me what to do with each download" setting makes it prompt per file even with `saveAs: false`.
- **Bottle data from Whiskybase**: automated fetching is **not possible**. Tested 2026-12-23: plain and browser-like `curl` both get `HTTP 403` with `cf-mitigated: challenge` (Cloudflare bot challenge). Don't try to get around it (headless-browser stealth, challenge solvers); that is evading the site's access control. Pages must be loaded by the owner in a real browser. Workflow: save the Whiskybase page as `pull_info/<wb_id>.html`, run `pull_info.py` *inside* `pull_info/` (cwd-relative), copy entries from `out.yml` into `bottles.yml`, then: rename the key (out.yml keys by WB id), map producer/bottler display names to ids, blank `Distillery Bottling`, and resolve anything marked `# check!`. For ports, unused pages are in `agents/port_cache/wb_html/`; `pull_info/html_done/` holds the used ones (PORTER §2, §4).
- **Porting old-blog posts**: see **`agents/PORTER.md`**. `agents/old_blog.py fetch <placeholder>` pulls an old post through the open WordPress REST API (`duckdrams.com/wp-json/wp/v2/`) and writes a port sheet. `old_blog.py status` lists port progress; `old_blog.py wb-links` makes shortcuts to the WB pages the remaining ports need (PORTER §2).
- **Validation**: `validate.py` (only checks for missing `post:`; `agents/check_refs.py` is a superset).

### Typical "add a new review" flow
1. Ensure the producer exists in `producers.yml` (and bottler in `bottlers.yml`), with classification strings matching `categories.yml`.
2. Add the bottle to `bottles.yml` (optionally via `pull_info`).
3. Move/add the review from `reviews_draft.yml` to `reviews.yml` with `bottle:` and `post:` set.
4. In the post, add `{% include review.html id="<review-id>" %}`; move the post from `drafts/` to `_posts/` when publishing.
5. Run `agents/check_refs.py`, regenerate the review index (and distillery pages if a new producer was added).

## 6. Posts

Front matter pattern:

```yaml
---
layout: single
title: "..."
date: YYYY-MM-DD
categories: Review      # only the six below; a list for several: [Review, "Fairs & Festivals"]
tags: []                # or ["Old blog"] for agent-ported posts; no other tags for now
header:
  overlay_image: https://files.emilmallmin.com/<img>
  overlay_filter: 0.5
  teaser: https://files.emilmallmin.com/<img>
---
```

Body = prose + `review.html` includes. Post slug (filename minus date) is what `reviews.yml: post:` must reference — a typo in either the filename or `post:` silently breaks the index link.

`drafts/_template.md` is the owner's post template: front matter as above (`categories: Review`, `coming_soon.png` header), a `review.html` include, a Markdown skeleton for porting old-blog reviews (Info / Nosing / Sipping / Comments / Score), a `{{ site.baseurl }}{% post_url … %}` link example, and a theme `gallery` snippet (`gallery_id:` list in front matter + `{% include gallery id="gallery_id" … %}`).

The only post categories (owner, 2027-01-01; also in a comment in `_pages/categories.md`): Review, Blind review, Travel, Fairs & Festivals, Experiment, Perspective. **A name with a space must be in a list**: `categories: ["Blind review"]`. Jekyll splits a plain string on spaces, quoted or not, so `categories: Blind review` gives the two categories "Blind" and "review" (same for `tags:`). The only tag for now: `Old blog`. All of `_posts/` follows this since 2027-01-01; `drafts/` was not touched, so check a draft's tags when it is published.

## 7. Known issues / observations (not yet fixed)

Reviewed with the owner 2026-12-25; everything below is **deliberately left for now**, unless marked "open question".

- **Expected `check_refs.py` hits** (owner's work in progress, leave alone):
  - 7 High Coast reviews point to post `whisky-unboxed`, still in `drafts/`. `make_index.py` skips them until it's published (`UNPUBLISHED_POSTS`, §5).
  - Posts include reviews not yet in `reviews.yml`: `clynelish-12-tb` (clynelish-for-the-people). Not finished.
- `distillery-index.md` bottler links point to non-existent pages (bottler pages = future task).
- `index.html`: the disabled feature row is "commented out" with `<!-- … -->` *inside the YAML front matter*. YAML doesn't know HTML comments, so it parses as a junk key `<!-- feature_row`. Harmless, but `#` is the right way to comment there. The `intro:` key is still lorem-ipsum (unused).
- `glasgow-batch01` has `post: autumn-black-box`, but its include was dropped from that post in commit ce298db (2026-12-18), so its index link finds no anchor. Open question: restore it?
- `review-string.html` is unused and outdated (owner: leave it).
- Deliberate, don't "fix": Glenfarclas `region: Highlands` (it markets itself as Highland). Ardmore `region: Speyside` (owner, 2026-12-31).
- A bottle may have several reviews with different review keys (e.g. `irish-21-tbwc` and `irish-whiskey-21-tbwc`, two tastings in two posts, one bottle). That's fine; don't "deduplicate" reviews.
- The `irish-whiskey` pseudo-producer has no class and is currently unused.

Ask the owner before fixing these; some may be deliberate.

## 8. Future tasks mentioned by the owner

- Make the site buildable locally.
- Bottler pages.
- ~~Display the (three-tier-2026) score.~~ Done by owner (2026-12 merge).
- ~~Port legacy placeholder posts from the old blog.~~ Done 2026-12-31.
- See also `TODO.md`.

## 9. Changelog

- **2026-12-22** (session 1): Created this file and `agents/check_refs.py`. Renamed bottler `irish-whiskeys` → `irish-whiskies` (key and name) to match `lady-of-arms-5`; fixed `living-souls` indentation in `bottlers.yml`; blanked 7× `bottler: Distillery Bottling` and mapped `bottler: That Boutique-y Whisky Company` → `tbwc` (`irish-whiskey-21-tbwc`) in `bottles.yml`; fixed `reviews-from-distillery.html` (assigns `_producer`, so line reviews show on the parent distillery page); `make_index.py` now resolves paths from the repo root and writes to `_includes/review-index.html`; regenerated the index; moved test post `_posts/2025-12-26-test-post.md` → `drafts/_2025-12-26-test-post.md`. Owner fixed the swapped Clynelish ages manually.
- **2026-12-22** (session 1, after the owner merged work from another machine): the merge brought ~55 reviews, ~50 bottles, ~25 producers, a score display, an old-blog index page, the post template and baseurl config (details are spread through this file). Regenerated the review index (the merged one had a duplicated Speyside block). In `bottles.yml`: blanked 7 more `Distillery Bottling` and mapped `Caskhound`/`Signatory Vintage`/`Douglas Laing` → ids. Extended `check_refs.py` (post includes, bottler kind). Remaining issues are listed in §7.
- **2026-12-22**: the GitHub build failed with `Could not parse name of post "…" in tag 'post_url' … in agents/MAINTAINER.md`. GitHub Pages renders this notes file as a page, and a Liquid example in §6 broke the build. Fix: added `exclude:` to `_config.yml` (agents/, CLAUDE.md, README.md, TODO.md, pull_info/, scripts, notes file).
- **2026-12-23**: Confirmed Whiskybase blocks scripted fetches (Cloudflare challenge). Built the Whiskybase bookmarklet (`agents/wb_bookmarklet.*`, `agents/make_bookmarklet.py`). `pull_info/` left unchanged at the owner's request. Set the display name of bottler `irish-whiskies` back to "Irish Whiskeys", as Whiskybase spells it (the key stays `irish-whiskies`). Added `wb_code` to 14 bottlers (codes taken from saved WB pages, plus PST for thompson-bros from the owner) and code-based matching in the bookmarklet.
- **2026-12-23**: Started porting old-blog posts. Created `agents/PORTER.md` and `agents/old_blog.py` (the old blog's REST API is fetchable, unlike WB). Trial port of "Jura, again": 4 bottles + 4 reviews added, post rewritten, index and bookmarklet regenerated. Bottle images are stopgap old-blog URLs (`source: old-blog`). After the owner's feedback: PORTER.md rules updated; `pull_info.py` now takes file arguments (any filename, id from the canonical link) and `-o`, and is importable (`keep_raw=True`); `old_blog.py fetch` includes saved WB pages; `agents/port_cache/` added to `.gitignore`. Set `permalink: /:year/:month/:day/:title/` in `_config.yml` (post URLs no longer contain categories; the old blog used the same pattern; all links between posts use `post_url`/`relative_url`, so they follow).
- **2026-12-23**: Ported "Waiter, there's a fly in my Balmenach!" (see PORTER.md log). Added producer `balmenach`. `distilleries.py` made cwd-independent and run: 58 producers that had no page got one (existing 64 unchanged).
- **2026-12-24**: Ported "Three Indris" (see PORTER.md log). Added producers `piccadily` + line `indri`, country India (`categories.yml` + hand-written TOC in `_pages/review-index.md`). Noticed: Taiwan/The Netherlands index sections are empty because `kavalan`/`zuidam` say `World Whisky` (§7). `old_blog.py fetch` timed out once at the proxy; a retry worked.
- **2026-12-24** (later): Ported three June 2025 posts (Ghost Safari: Colebank Dhu, Maggie, Glorious Glen Elgin) with three parallel subagents that wrote proposals to `agents/port_cache/`, merged by the supervisor (workflow in PORTER.md §7). Added 5 bottles, 8 reviews, producer `glen-elgin`, bottler `asta-morris`; index, bookmarklet and distillery pages regenerated. Moved 8 WB pages the owner had saved in `agents/` to `agents/port_cache/`. New known issues in §7 (duplicate keys, producers without category).
- **2026-12-24** (evening): Second subagent batch: Summer Nevises, Ardnamurchan, Black Box July (PORTER log). 18 bottles, 18 reviews; producers `ardnamurchan`, `benromach`, `raasay`, `cotswolds`; country England added to `categories.yml` and the index TOC. New `agents/merge_port.py` for the merge step. Index, bookmarklet, distillery pages regenerated (4 new pages). First ⭐ marks in `stoplight-2024` (stored in `mark:`, not displayed). Then updated the 18 bottles from WB pages the owner saved; no `source: old-blog` images remain in `bottles.yml`.
- **2026-12-25**: Went through §7 with the owner. Owner fixed the Craigellachie post filename. Fixed: `World Whiskey` → `World Whisky` everywhere (categories, producers, TOC); `kind` for zuidam/kavalan; `distillery:` for `ben-nevis-peated`/`glasgow-1770`; Caol Ila peated; `Highland` → `Highlands`; removed outdated section comments in `producers.yml`; Compass Box restructured (parent + 2 lines + bottler, see §3.2; old `compass-box-bleded-malt` page deleted); new `undisclosed-single-malt` for `tutti-frutti`; `vintage-malt-co` kind; `souce`, "Supersition", stray `released`, `before reveal`; batching/size/price normalised (§3.1), plus 2 bottles with `small_batch` in `series:` moved to `batching:`. **Added class `Single Malt` to clynelish, glenfarclas, fettercairn, brora, bladnoch: 26 reviews had been missing from the index.** `check_refs.py`: duplicate-key + classification checks. `old_blog.py`: several posts per `fetch`, WB pages in `agents/` found too, aliases for the three 2023-03-23 posts. Index, distillery pages, bookmarklet regenerated.
  Later: added the "DD save WB page" bookmarklet (`agents/wb_save_bookmarklet.js`) and a Save HTML button in the main panel (§5).
  Batch port of 10 posts (2025-01-11 … 2025-05-04) with 5 parallel subagents, see PORTER §8: 42 bottles, 42 reviews, 15 new producers/lines, 6 new bottlers; index, bookmarklet, distillery pages regenerated. `pull_info.py` no longer crashes on a proof strength ("70 (proof)"). Typo policy widened by the owner (PORTER §5).
  Follow-up: class for `glasgow` (Single Malt) and `gortinore-irish` (Blended Irish Whiskey); new line `great-northern-single-pot-still` (Lady of Arms). Deleted the duplicate bottle `irish-whiskey-21-tbwc` (same WB id 274046); both of its reviews now use `irish-21-tbwc` (producer `tbwc-irish-whiskey`; release year and RRP copied over). Renamed `tullibaridine-malaga` → `tullibardine-malaga` (bottle, review, post include). `clynelish-10-eld` size 3 → 30; `benrinnes-15-eld-xmas` `outturn: yes` → `natural_color: yes`; "way string" → "way strong". `check_refs.py` is down to the expected work-in-progress hits.
  Ported four posts (2025-10-22, 10-31, 11-19, 12-13; PORTER §8): 24 bottles, 24 reviews, 9 producers/lines, 3 bottlers, country USA, class Rum (+ TOC). `review.html`: `wb_url` is now reset per review (Liquid variables leak between includes, so a bottle without a WB id linked to the previous bottle's page). `old_blog.py`: score bars kept inline, tables with images keep their labels, an empty WB distillery no longer maps to `secret-irish-single-malt`. It needs `duckdrams.com` allowed in the sandbox.
- **2026-12-26**: Ported six posts (2025-09-14, 09-24, 09-26, 09-27, 10-18, 10-20; PORTER §8): 12 bottles, 12 reviews, producers `ballindalloch` and `teaninich`; index, bookmarklet, distillery pages regenerated.
  Later: ported three posts (2025-08-09, 08-10, 08-24; PORTER §8): 8 bottles, 8 reviews, producers `tbwc-spirit-drink` and `thompson-bros-spirit-drink`; index, bookmarklet, distillery pages regenerated.
  Later: categorization overhaul with the owner. `distillery:` → `parent:` on all lines; new kind `blender-line` (TBWC, Compass Box, Johnnie Walker, Thompson Bros., with new parents `tbwc`, `johnnie-walker`, `thompson-bros`); undisclosed Scotch malts as a hierarchy, plus the index section "Undisclosed"; removed producers `ben-nevis-peated`, `bruichladdich-unpeated`, `bunnahabhain-unpeated` and `glenallachie-peated` (and their pages) in favour of `production.peated` on the bottle; default `peated` filled in for 44 producers (from general knowledge, not from the posts); `undisclosed: yes` on 22 more bottles. `review.html` no longer calls unknown peat status "Unpeated". `distillery-index.md` skips children named like their parent. The Liquid changes could not be tested locally.
  Later: prepared four 2026 drafts (Daftmill, Lost places, Smögen, Random; still in `drafts/`): 12 bottles from saved WB pages, 12 reviews (`three-tier-2026`, the numeric score in `wb_score`), bottlers `rolf-kaspar`, `ad-rattray`, `decadent-drinks`; bookmarklet rebuilt, index not (§7). Open: which Daftmill `daftmill-2007-twe` really is (WB252021 or WB171952).
- **2026-12-27**: Completed the post `autumn-black-box` from the owner's notes and saved WB pages: 5 new bottles, 8 reviews, producer `starward`, country Australia (+ TOC), pseudo-bottler `emil` (§3.3). `review.html` leaves out the ABV when it is empty (untested locally). Index (now including the four posts published since 2026-12-26), distillery pages and bookmarklet regenerated.
  Later: moved three reviews from `reviews_draft.yml` into posts: wolfburn-12 and ben-nevis-22-wn to `random`, mortlach-11-sv100proof to `autumn-black-box` (tasted in June, placed first): 2 bottles, bottler `whiskynerds`; fixed the Mortlach's image URL. Renamed `laphroaig-10-ad` → `laphroaig-14-ad`.
  Later: ported five posts (2025-08-31, 09-03, 09-08, 09-10, 09-12; PORTER §8): 21 bottles, 21 reviews, producers `glentauchers`, `allt-a-bhainne`, `miltonduff`, `pittyvaich`, `glenwyvis`, `bimber` and line `old-rhosdhu`, bottlers `best-dram`, `c-dully`, `spirit-stock`, `creative-whisky-co`; `wb_code: MMcK` for `carn-mor`. Index, bookmarklet, distillery pages regenerated.
- **2026-12-28**: Ported four posts (2025-04-13, 04-30, 05-27, 09-13; PORTER §8): 15 bottles (one a combined entry for three Port Charlottes, PORTER §3.4), 12 reviews, producers `lindores`, `kingsbarns`, `lagg`, `ardnahoe`. Index, bookmarklet, distillery pages regenerated. Then set `ncnean` to `region: Highlands` (owner).
- **2026-12-29**: Ported six posts (2024-10-27, 10-30, 11-15, 11-20, 12-08, 12-14; PORTER §8): 19 bottles, 21 reviews, producers `dailuaine`, `dalwhinnie`, `undisclosed-cognac`, bottler `spheric-spirits`. Index, bookmarklet, distillery pages regenerated. Then (owner) `imperial` moved to `region: Speyside`, and `springbank-13-local-barely-2023` renamed to `springbank-13-local-barley-2023` (bottle, review, post include).
  Later: ported eight posts (2024-09-14, 09-28, 09-29, 10-04, 10-05, 10-13, 10-19, 10-27 Craigellachie; PORTER §8): 24 bottles, 24 reviews, producers `glenlossie`, `port-dundas`, `torabhaig`, bottlers `old-friends`, `whisky-cellar`, `whiskymax`, `distillers-agency`, `qvid`. Index, bookmarklet, distillery pages regenerated. New rules from the owner: WB pages of ported posts move from `agents/port_cache/` to `pull_info/html_done/`, and old-blog photos of bottles without a WB image go to R2 (PORTER §2, §4).
  Later: the owner added `old_blog_media/` (now in `.gitignore` and `exclude:`). New `agents/collect_images.py` gathers the images to upload in `agents/port_cache/r2_upload/` and renames `img_<number>` files (PORTER §2 step 6). First run: the 12 images of the eight posts above, 3 of them renamed.
- **2026-12-30**: Ported the Edinburgh travel post (2024-07-24; PORTER §8): 1 bottle, 1 review, producer `bonnington`, 12 images in `r2_upload/`. Index, bookmarklet, distillery pages regenerated.
  Later: ported `limburg-whisky-fair-2023` (PORTER §8): prose and 20 images only, no data changes.
  Later: prepared the draft `drafts/_2026-10-02-whisky-unboxed.md`: producer `high-coast`, 7 bottles from saved WB pages, 7 reviews; the owner's loose notes left in the post. Distillery pages and bookmarklet regenerated, index not (post unpublished). The core-range batches can't be verified, so their age and vintage are empty (WB values in comments; owner).
  Later: `old_blog.py wb-links` (PORTER §2). First run: 61 unported posts, 128 WB pages to save in 9 batches, 7 optional. The old posts' JSON is now cached in `port_cache/`. The owner then saved all 128 pages to the new folder `agents/port_cache/wb_html/`, now the one place for unused WB pages (docs and `old_blog.py` updated).
  Later: ported the 13 remaining posts from 2024-04-26 to 2024-09-04 (PORTER §8): 33 bottles, 33 reviews, producers `deanston`, `macduff`, `glenkinchie`, `white-heather`, `ballantines`, `master-of-malt-blend`, `tbwc-blend`, `murray-mcdavid` (+ 2 lines) and three Armagnac estates, bottlers `home-of-malts`, `darroze`; `wb_code` MSWD for `carn-mor`. Index (High Coast lines removed by hand, §7), bookmarklet, distillery pages regenerated. New rules from the owner: WB's value wins over the post's (PORTER §4), and obvious typo fixes aren't reported (PORTER §2, §5).
  Later: the "All drams" table of contents is now generated by `make_index.py`, with review counts; `UNPUBLISHED_POSTS` replaces removing the High Coast lines by hand (§5).
  Later: started the draft `drafts/_2026-08-30-yesteryear-gm.md`: provisional header and the 5 G&M review includes; no prose yet. Fixed typos in those reviews and blanked the junk `released` of `royal-lochnagar-1970-gm`. Index regenerated; the owner wants these 5 in it, so don't add `yesteryear-gm` to `UNPUBLISHED_POSTS`.
  Later: ported the last 14 posts from 2024 (2024-01-12 to 2024-04-21; PORTER §8): 54 bottles, 55 reviews, producers `holyrood`, `harris`, `clydeside`, `annandale`, `eden-mill`, `glen-mhor`, `glenglassaugh`, `spheric-blended-malt` and line `kingsbarns-new-make`, bottlers `wemyss`, `global-whisky`, `whisky-druid`, `scotch-universe`, `alba-import`; `wb_code` SpSp for `spheric-spirits`. Index, bookmarklet, distillery pages regenerated. The `yesteryear-gm` hits of `check_refs.py` are gone (post published).
  Later: `yesteryear-gm` turned out to duplicate the owner's post `proper-old-school` (same date, same 5 reviews). Deleted it and pointed the 5 G&M reviews to `proper-old-school`. Index regenerated.
  Later: `baby-blend-1-emil` is a Scotch blended malt, not a spirit drink (owner): new producer `home-experiment-blended-malt`. `home-experiment-spirit-drink` stays for the other home experiment. Index, bookmarklet, distillery pages regenerated.
  Later: ported the 14 posts from 2023-10-13 to 2023-12-19 (PORTER §8): 29 bottles, 30 reviews, producers `knockdhu` (+ line `ancnoc`), `kyro`, `hart-brothers-blended-malt`, `north-star-blended-malt`, `hunter-laing-blended-malt`, `home-experiment-blended-grain`, bottlers `wallace-young`, `hart-brothers`, `glenscoma`. Index, bookmarklet, distillery pages regenerated.
- **2026-12-31**: Ported the 11 remaining posts from 2023-05-28 to 2023-10-12 (PORTER §8): 20 bottles, 21 reviews, line `dornoch-new-make`, bottler `whisky3`, 62 images in `r2_upload/`. Index, bookmarklet, distillery pages regenerated.
  Later: `make_index.py` keeps each line's reviews together (own reviews first, then lines) and marks blind tastings with ◼️ (§5). Index regenerated.
  Later: ported the last 10 posts from 2023 (2023-04-20 to 2023-05-27; PORTER §8), so no placeholders are left: 14 bottles, 14 reviews, producer `ardmore`, bottlers `langside`, `edition-spirits`, 118 images in `r2_upload/`. Two aliases added to `old_blog.py`. Index, bookmarklet, distillery pages regenerated.
  Later: review `ncnoch-px` pointed to the bottle `ncnoch`; now to `ncnoch-px`, with producer `home-experiment-blended-malt` and bottler `emil` (owner: a blended malt despite the added PX). `home-experiment-spirit-drink` is now unused. Index, bookmarklet, distillery pages regenerated.
  Later: post fixes: image for `bowmore-26-nss` (R2); `bowmore-25-distillers-anthology-01` linked to WB230885 (image, cask, outturn, colour, filtration), its own photo moved to a gallery in `more-bow`. Bookmarklet regenerated.
- **2027-01-01**: Proofread the 51 posts that weren't ported by agents (agent ports = PORTER §8 = exactly the 119 posts tagged `Old blog`), and their 216 reviews, by the rules of PORTER §4–§5: about 550 small corrections, a few of them factual. 56 of their 214 bottles were compared with saved WB pages; the others have no saved page. The 23 hand ports that exist on the old blog were compared with the originals: no copying errors that matter. Wrong front-matter dates fixed in `duckdrams-takes-flight`, `inchmurrin-1997`, `the-grand-glenfarclas-gustation` and `park-life`, which changes their URLs. Index regenerated. Unfinished sentences and doubtful facts were reported to the owner, not changed.
  Later (owner): restored the closing paragraph of `big-pursuit`; spelling is "kaffir lime" (not keffir/makrut); Loch Lomond counts as Highland (`non-islay-peat-1`).
  Later: cleaned up post categories and tags (§6): `benrinnaissance` → Review, `31-30-29-22-26-25` → Blind review; every tag except `Old blog` removed from `_posts/`. Every post with a blind review (`sample_context.blind` in `reviews.yml`) now has `Blind review` (owner): alone if all its reviews are blind, next to `Review` if only some are (`bowies-and-laphies`, `this-and-that`).
