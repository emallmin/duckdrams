# DuckDrams – Maintainer Notes (for agents)

Read this first. It is the shared memory between maintainer-agent sessions.
Update it when you learn something non-obvious; mark things you are unsure of with **(?)**.
Keep a short entry in the changelog (§9) for every work session.

Last updated: 2026-12-22.

---

## 0. Ground rules

- **Never `git commit` or `git push`.** The owner (Emil) does all git operations. Editing, creating, moving files is fine.
- Follow the shell-command style in `/CLAUDE.md` (no leading `cd`, no `VAR=… cmd`, no `$(…)`/loops, no multi-line `python -c`; write scripts to `$TMPDIR`/scratchpad or `agents/` instead). This avoids manual approval prompts.
- Python env: **`~/miniforge3/envs/whisky/bin/python`** (has `pyyaml`, `pandas`, `python-slugify`, `bs4`). The base `python3` has none of these. **If a package is missing, tell the owner — they install it; don't install yourself.**
- You may freely create files in `agents/` (notes, helper scripts, reports).
- The `_data/*.yml` files are long and hand-edited. Make surgical edits; never reformat, re-sort, or round-trip them through a YAML dumper (comments and `#` placeholders would be lost).

## 1. What the project is

- **DuckDrams**: a personal static blog about whisky (and other spirits): reviews, trip reports, tastings.
- Jekyll site using the **Minimal Mistakes** remote theme (`remote_theme: mmistakes/minimal-mistakes` in `_config.yml`). Layouts (`single`, `home`, `posts`, `categories`, `tags`), `feature_row`, `gallery`, author sidebar, lunr search, etc. come from the theme, which is **not** vendored here. Check the theme docs (mmistakes.github.io/minimal-mistakes) before inventing layout features.
- **Deploy:** owner pushes to GitHub (`origin` = github.com/emallmin/duckdrams); **GitHub builds and deploys** the site. Build/deploy config (and presumably the `/duckdrams` baseurl) lives in GitHub's web settings, not in the repo. Site is served at `emilmallmin.com/duckdrams`.
- **No local build** yet (no Ruby/Jekyll installed, no `Gemfile`). Making it buildable locally is a possible future task. Until then, Liquid changes can only be verified after deploy — reason carefully about them.
- The old blog lived at `duckdrams.com` (URLs `/YYYY/MM/DD/slug/`). Many 2023–2024 posts are "Legacy" placeholders being ported from it.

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
| `_data/navigation.yml` | Top nav menu (theme feature). |
| `_posts/` | Published posts `YYYY-MM-DD-slug.md`. Also contains `make_post.py`. |
| `drafts/` | **Staging area** for unpublished posts, filenames prefixed `_` (Jekyll ignores them). Move to `_posts/` (drop the `_`) to publish. Also holds `_2025-12-26-test-post.md`, a test post for theme features (gallery etc.). |
| `_pages/` | Static pages: `review-index.md`, `distillery-index.md`, `posts.md`, `categories.md`, `tags.md`, plus `make_index.py`. Included via `include: ["_pages"]`. |
| `_pages/distilleries/*.md` | One generated page per producer (`/distilleries/<id>/`). |
| `_includes/` | Liquid partials (see §4). |
| `assets/css/main.scss` | Theme import + custom CSS (`.bottle-image` float). |
| `assets/images/avatar.jpg` | Author avatar. Most other images live externally at `files.emilmallmin.com` or `static.whiskybase.com`. |
| `index.html` | Home/splash page (`layout: home`, still placeholder text). |
| `distilleries.py` | Generates `_pages/distilleries/<producer-id>.md` for every producer. |
| `validate.py` | Small checker: lists reviews with an empty `post:`. |
| `pull_info/` | Whiskybase scraper (see §5). |
| `TODO.md` | Owner's todo list. |
| `agents/` | Agent notes (this file) and helper scripts (`check_refs.py`). |

## 3. Data model

Relationships: **review → bottle → producer (→ parent distillery if `kind: line`)**, and **bottle → bottler**; **review → post** (by slug).

### 3.1 `bottles.yml`

Key = bottle id. Loose convention: **`<distillery>-<age or vintage>-<bottler-abbrev>`** (e.g. `glen-keith-29-mmd`); sometimes a name or series instead (`sideburn-35-pst`, `classic-of-islay-2024`). Schema:

```yaml
bottle-id:
  production:   { vintage, producer }          # producer = key in producers.yml
  maturation:   { age, cask }                  # age empty => "NAS"
  bottling:     { bottler, batching, abv, outturn, natural_color, unchillfiltered, bottling_date, size }
                                               # bottler = key in bottlers.yml; EMPTY = official/distillery bottling
  marketing:    { series, name, released, rrp: { amount, currency } }
  meta:         { whiskybase_id, image: { url, source } }   # source: whiskybase | self
```

- **`bottler:` empty means official bottling.** Keep it that way (no `distillery-bottling` pseudo-bottler for now). A value like `Distillery Bottling` is a Whiskybase-import artifact → blank it.
- Bottler abbreviations in ids: `sv` Signatory Vintage, `mmd`/`mm` Murray McDavid, `pst` Thompson Bros, `tbwc` That Boutique-y, `mom` Master of Malt, `bbr` Berry Bros, `bwh` Brühler Whiskyhaus, `twj` The Whisky Jury, `nss` North Star, `eld` Elixir, `ch`/`chwh` Chorlton, `ca` Cadenhead's, `gm` G&M, `dl` Douglas Laing, `hl` Hunter Laing, `ad` Adelphi, `je` James Eadie, `dt` Duncan Taylor, `jw` Jack Wiebers, `wm` Wilson & Morgan, `mos` Malts of Scotland.

### 3.2 `producers.yml`

Key = producer id. `kind` is one of:
- `distillery` – has `category`, `class`, `region`, `country`, `status` (active/closed), `peated`, optional `owner`, `founded`, `style`.
- `line` – a sub-brand/style of a distillery (e.g. `ledaig` → `tobermory`, `bruichladdich-unpeated` → `bruichladdich`). Has `distillery: <id>` and usually only `peated`/`style`; **category/class/region/country are inherited from the parent distillery** (logic in `category-class-country-region.html` and `make_index.py: resolve_cccr`). A distillery's page also lists its lines' reviews.
- `blender` – blends/blended malts (e.g. `johnnie-walker-blend`, `tbwc-blended-grain`).
- `undisclosed` – pseudo-producer (e.g. `undisclosed-islay`).

The `category`/`class`/`region`/`country` **strings must match `categories.yml` exactly** or the review silently falls out of the index. `status: closed` (any case) shows a 💀 in the review header.

### 3.3 `bottlers.yml`

Key = bottler id → `{ name, kind: bottler, status, country }`. All entries must be top-level (watch indentation). Bottlers will eventually get their own pages (future task); currently `distillery-index.md` links them to non-existent `/distilleries/<bottler-id>/` pages.

### 3.4 `categories.yml`

List of `type: category` items; each has `items` of `type: class` (Scotch, Irish, Eau-de-vie, Other) or `type: country` (World Whiskey). Scotch Single Malt further has `type: region` sub-items. Order here = order in the review index.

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

**Grading systems** (`review.grade.system`). **Only `three-tier-2026` is current; every other system is "legacy".** Legacy grade data is kept in the YAML for the owner's reference but is intentionally **not displayed** (do not convert or delete it). The index tags non-current reviews `[legacy]`. Even the current score isn't displayed yet (TODO "Display score").

| system | fields | count |
|---|---|---|
| `three-tier-2026` | `score` (`⁎`, `⁎⁎`, `⁎⁎⁎`, `⁕⁕`, or numeric), opt. `wb_score` | ~62 (current) |
| `stoplight-2024` | `mark`, `deliciousness`, `fun_factor`, `value`, `punchline` | ~24 |
| `original-2023` | `score` (emoji label), `heart`, `wb_score`, `punchline` | ~15 |
| `onlyheart-2025` | `heart` | ~11 |
| `categorical-2023`, `categorical-2023-10`, `march-2024` | `score` (emoji label) | |
| `multidim-2025` | `nose_/sip_deliciousness`, `nose_/sip_fun_factor` | 4 |
| `Legacy` | `score` | 8 |

Note: `review.html` contains a `multidim-2025` branch that never fires (it reads `review.grade.system` instead of `review.review.grade.system`). That non-display is **intentional — don't "fix" it.**

### 3.6 YAML gotchas (important!)

- The owner uses `#` as a "to fill in" placeholder (`name: #`, `amount: ###`). In YAML `#` starts a comment, so these values are **null**. Intentional; don't "fix" them into strings.
- Booleans appear as `yes`/`no`/`true`/`false` interchangeably (PyYAML reads `yes`/`no` as bool).
- Inline comments are used as notes (`kilchoman-8: #bruhler 3`). Preserve them.
- A literal `#` inside a value must be escaped/quoted (see `"Blended Grain \#1 Batch 3"`).

## 4. Liquid includes (`_includes/`)

| File | Role |
|---|---|
| `review.html` | **Main review renderer.** Used in posts as `{% include review.html id="<review-id>" %}`. Renders header (producer, name, age/NAS, vintage, ABV, bottler), Whiskybase-linked bottle image, grey info line (category/class/region, cask, style/peated, integrity, availability, sample), then intro/nosing/sipping/comments. `<h2 id="<review-id>">` gives each review an anchor. |
| `review-href.html` | Returns the URL of the post containing a review (`site.posts` matched by `slug` == `review.post`) + `#<review-id>`. Used by the index so entries jump to the review header in its post. |
| `review-string.html` | One-line review label (Liquid version; superseded by `make_index.py`, unused). |
| `category-class-country-region.html` | Resolves category/class/country/region for a review incl. line→distillery inheritance; returns a `^`-joined string. |
| `review-index.html` | **Generated** by `make_index.py`; included by `_pages/review-index.md`. Do not hand-edit; regenerate. |
| `review-index_OLD.html`, `review-index_LIQ.html` | Previous/alternative versions (the pure-Liquid index was the original approach). |
| `reviews-from-distillery.html` | Lists all reviews for a producer id, including reviews of its `line`s; used by `_pages/distilleries/*.md`. |
| `legacy.html` | Grey note "post from the old blog using a legacy scoring system". |

## 5. Scripts & workflows

All work from any cwd unless noted; use the `whisky` env python.

- **Regenerate the review index**: `~/miniforge3/envs/whisky/bin/python _pages/make_index.py` → writes **`_includes/review-index.html` directly** (since 2026-12-22). Groups by `categories.yml`, sorts by distillery then age, `<br>` between producers, lines shown as `Distillery: Line`, hrefs via `review-href.html`, `[legacy]` for non-`three-tier-2026`. Regenerate after any change to reviews/bottles/producers that affects the index.
- **Check data integrity**: `~/miniforge3/envs/whisky/bin/python agents/check_refs.py` — checks review→bottle/post, bottle→producer/bottler, line→distillery, and malformed bottler entries. Run after data edits.
- **Distillery pages**: `distilleries.py` writes `_pages/distilleries/<id>.md` for every producer (overwrites). Uses relative paths → **run from repo root** (needs `cd`, so ask/let the owner run it, or pass absolute paths in a scratch copy).
- **Legacy placeholder posts**: `_posts/make_post.py` reads `_posts/input.txt` (lines `YYYY-MM-DD "Title"`) and writes placeholder posts linking to the old blog.
- **Bottle data from Whiskybase**: save the Whiskybase page as `pull_info/<wb_id>.html`, run `pull_info.py` *inside* `pull_info/` (cwd-relative), copy entries from `out.yml` into `bottles.yml`, then: rename the key (out.yml keys by WB id), map producer/bottler display names to ids, blank `Distillery Bottling`, and resolve anything marked `# check!`. `html_done/` holds processed pages.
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
categories: Review | whisky | Legacy ...   # inconsistent, see TODO "Fix post tags and categories"
tags: [review]
header:
  overlay_image: https://files.emilmallmin.com/<img>
  overlay_filter: 0.5
  teaser: https://files.emilmallmin.com/<img>
---
```

Body = prose + `review.html` includes. Post slug (filename minus date) is what `reviews.yml: post:` must reference.

## 7. Known issues / observations (not yet fixed)

- `producers.yml`: `glasgow-1770` (line) has no `distillery:` (should presumably be `glasgow`); `zuidam`, `kavalan` have no `kind`; World category spelled `World Whisky` (zuidam, kavalan) vs `World Whiskey` in `categories.yml`; Glenfarclas region `Highlands` (normally Speyside); `caol-ila` is `peated: no`; `royal-brackla`/`tullibardine`/`wolfburn` sit under the Speyside comment but say Highland(s); `"Highland"` vs `"Highlands"` inconsistency (the index uses `Highlands`); `compass-box-bleded-malt` typo.
- `bottles.yml`: `inchmurrin-23-lt` has `souce:` typo in `meta.image`; `jura-superstition` series "Supersition"; `size` sometimes `"700 ml"`; `batching` values mixed (`single_cask`, `small_batch`, `small-batch`, `small batch`, `Core Range`).
- `reviews.yml`: some entries use `market_context.price` instead of `estimated_price`.
- `review-index.md` TOC links `#wold-whiskey` (typo for `#world-whiskey`); duplicate heading ids (`single-malt`, `single-grain` under both Scotch and Irish) so Irish TOC links jump to Scotch.
- `distillery-index.md` bottler links point to non-existent pages (bottler pages = future task).
- `index.html` still has placeholder text and three identical feature rows.

Ask the owner before fixing these; some may be deliberate.

## 8. Future tasks mentioned by the owner

- Make the site buildable locally.
- Bottler pages.
- Display the (three-tier-2026) score.
- See also `TODO.md`.

## 9. Changelog

- **2026-12-22** (session 1): Created this file and `agents/check_refs.py`. Renamed bottler `irish-whiskeys` → `irish-whiskies` (key and name) to match `lady-of-arms-5`; fixed `living-souls` indentation in `bottlers.yml`; blanked 7× `bottler: Distillery Bottling` and mapped `bottler: That Boutique-y Whisky Company` → `tbwc` (`irish-whiskey-21-tbwc`) in `bottles.yml`; fixed `reviews-from-distillery.html` (assigns `_producer`, so line reviews show on the parent distillery page); `make_index.py` now resolves paths from the repo root and writes to `_includes/review-index.html`; regenerated the index; moved test post `_posts/2025-12-26-test-post.md` → `drafts/_2025-12-26-test-post.md`. Owner fixed the swapped Clynelish ages manually.
