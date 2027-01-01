# Porting posts from the old blog (for agents)

Playbook for moving posts from the old WordPress blog (duckdrams.com) into this
Jekyll site. Read `agents/MAINTAINER.md` first (ground rules, data model). Add to
this file whenever a port teaches you something; mark guesses with **(?)**, and
add a line to the port log (§8) for every post you port.

Last updated: 2026-12-31 (the last 10 posts from 2023, 2023-04-20 to 2023-05-27; no placeholders are left in `_posts/`).
`agents/port_cache/` is git-ignored scratch space, regenerable except `wb_html/` (saved by hand by the owner: never delete).

---

## 1. Division of labour

| Step | Who |
|---|---|
| Fetch the old post, HTML → Markdown, split into prose / review blocks, pull out spec lines, WB ids, images, internal links, map old links → new posts | **script** `agents/old_blog.py` |
| Choose bottle/review keys, fill `bottles.yml` + `reviews.yml`, split tasting text into nosing/sipping, map the grade, write the post body, list doubts | **agent** (needs judgement) |
| Collect the images to upload in one folder, with sensible names (§2 step 6) | **agent**, with `agents/collect_images.py` |
| Bottle images + missing specs from Whiskybase (bookmarklet), upload the collected images to R2, proofread, commit | **owner** |

Whiskybase can't be fetched by script (Cloudflare), see MAINTAINER §5. The old blog
**can**: its WordPress REST API is open (`/wp-json/wp/v2/posts?slug=…`), so no manual
page download is needed.

## 2. Workflow for one post

Given several posts? Read §7 first: you choose whether to port them all yourself or use subagents.

1. `~/miniforge3/envs/whisky/bin/python agents/old_blog.py fetch _posts/<placeholder>.md`
   → writes `agents/port_cache/<old-slug>.port.md` (plus the raw API JSON). Read the sheet;
   open the raw JSON only if the sheet looks wrong. `--refresh` re-downloads.
2. For each REVIEW BLOCK in the sheet:
   - If the WB id is already in `bottles.yml` (the sheet says so), reuse that bottle.
   - Else add a bottle (§4) next to its distillery siblings in `bottles.yml`. If the owner
     saved the WB page (see §4), the sheet includes its data.
   - Add the review (§5) to `reviews.yml` next to reviews from the same era/distillery.
3. Rewrite the placeholder post in place (same filename, so URL and date stay put) (§6).
4. Run `agents/check_refs.py`, `_pages/make_index.py`, and `agents/make_bookmarklet.py`
   (the bookmarklet's "already exists" warnings use the bottle keys and WB ids). If you added a
   producer, also run `distilleries.py` (repo root; works from any cwd) to create its page.
5. **Move the post's WB pages** from `agents/port_cache/wb_html/` to `pull_info/html_done/` (owner, 2026-12-29), once
   the port is merged and checked. `old_blog.py fetch` also looks there, so nothing is lost. Leave pages of
   posts that aren't ported yet in `wb_html/`.
6. **Collect every image that needs uploading to R2** in `agents/port_cache/r2_upload/` (owner, 2026-12-29), so the
   owner can drag them all into R2 at once: header images, body images (§6), and photos of bottles without a WB
   image (§4). The originals are in `old_blog_media/YYYY/MM/`, the same path as in the old upload URL:
   `~/miniforge3/envs/whisky/bin/python agents/collect_images.py 2024/09/bunna_logo.png 2024/09/img_5431.jpeg=black-box-1-minis.jpeg …`
   - `img_<number>` files must get a descriptive name (`=<new name>`, same extension). Look at the image first. For a
     bottle photo use the bottle key (`glenlossie-14-eld-xmas.jpeg`). Other names stay as they are, unless
     they clash with a different image already on R2.
   - Gallery images you can't tell apart by name: a slug describing the gallery plus `-1`, `-2`, … (owner, 2026-12-30).
   - First write the old filename in the post / `bottles.yml`, then run the script: it copies the files and changes
     the URLs in `_posts/` and `_data/bottles.yml` to the new names. "used in: NOTHING" means a URL is missing or wrong.
   - The script copies; never move or change files in `old_blog_media/`. The owner empties `r2_upload/` after uploading.
   - If an image isn't in `old_blog_media/`, say so in the report.
7. Report to the owner **in the chat** (not in a file):
   - that the images are ready in `agents/port_cache/r2_upload/`, and which were renamed (old → new);
   - every conflict between the old post and WB, and which value you used (default: WB, §4);
   - corrections whose resolution was **not** obvious (you had to guess the meaning, or cut something). Don't list
     obvious typos, misspellings and broken sentences (owner, 2026-12-30);
   - other inconsistencies: contradictory numbers, headings vs text, odd sentences;
   - remaining `# check!` items.
   Add a line to the port log (§8).

**Getting the WB pages in bulk** (2026-12-30): `old_blog.py wb-links` writes a Windows shortcut (`.url`) for every WB
bottle link in the unported posts to `agents/port_cache/wb_links/batch_NN/`, oldest post first. The owner double-clicks
`open_batch_NN.bat` to open a batch in one Edge window (opening many `.url` files at once fails: Windows asks for
approval and opens only the first), saves the tabs with the Edge extension (MAINTAINER §5) and moves the pages to
`agents/port_cache/wb_html/`. Rerunning it rebuilds the folders with only what is still missing (no saved page, not in
`bottles.yml`). 15 per folder, because Explorer won't open more selected files at once. `optional_mentions/`
holds bottles a post only mentions in passing (the hand-made `MENTIONS` list in the script); a port doesn't need them.

`old_blog.py status` writes `agents/port_cache/status.md`: every old post and whether its
new counterpart is ported, still a placeholder, or missing. Use it to pick work.

## 3. The old blog's formats

The old blog's layout and scoring changed over time. Record each format here as you
meet it.

### 3.1 "Experience ⚡ / Thoughts 💡" format (seen 2023-09)

Per bottle, a WP group block:
- `h2` heading `Jura 30yo (1991) *Bottler*` (centered, blue background).
- Left column: bottle photo. Right column: spec lines `**Type:**`, `**Alcohol:**`,
  `**Cask info:**`, `**Bottling info:**`, `**Price and availability:**`, `🔗 WhiskyBase` link,
  then an italic sample line.
- `### Experience ⚡`: optional italic one-liner (→ `intro`), then one paragraph that
  runs nose → palate (→ split into `nosing` / `sipping` at the first palate sentence).
- `### Thoughts 💡`: comments, ending with bold grade labels (`**Great Quality** ⭐`,
  `**Personal Favourite** ❤️`).
- A dotted separator (`hr.is-style-dots`) closes the block; prose after it is the post's outro.
- **Variant: several dated tastings** (seen 2023-10, Indri Trini): two headings
  `### Experience ⚡— July 2023` / `### Experience ⚡— October 2023` of the same bottle,
  and one `Thoughts` that compares them. Choice made: **one review**, each tasting split
  separately, with a date label in both fields:
  `nosing: <em>July 2023:</em> … <br><br><em>October 2023:</em> …`, and the same for `sipping`.
  The comments compare the two tastings, so splitting them into two reviews would cut the
  comments in half.
- **Seen 2024-01 – 2024-04 too** (14 posts, ported 2026-12-30), with `⚡Experience` / `💡Thoughts` headings. Blind
  variant (Christmas calendar): *Before reveal* / *After reveal* inside Thoughts → `comments.before_reveal` /
  `.after_reveal`. The nose/palate split is still by hand: find the first palate sentence.
- Notes that can't be split into nose and palate go in `sipping`, with `nosing` empty (owner, 2026-12-31; ledaig-17-eld-xmas).
- An asterisk in the review text can be the owner's own footnote mark (G&M, 2024-03-24: "coconut*"), not italics.
- The spec lines can be copy-paste leftovers (two Indian single casks said `Type: Scotch
  single malt`). `Type` isn't stored anywhere (the producer gives category/class), so ignore
  it, but mention it in the report.

### 3.2 "Emoji spec lines / stoplight table" format (seen 2025-06)

Per bottle, a WP group block:
- `h2` heading `St. Magdalene | 18yo (1964) | 40% |Gordon & MacPhail` (distillery | age (vintage) |
  ABV | bottler).
- Spec lines with emoji labels, each emoji on its own line followed by its value: 🌐 type (ignore,
  as in §3.1), 🪵 cask, 🔆 bottling info (e.g. "unchillfiltered"), 💲 price/availability,
  🔗 Whiskybase link. "no info" means nothing stated → leave the field empty.
- Italic sample line → `sample_context.desc`.
- `### 🗒️ Tasting notes` with italic sub-labels *Nosing* / *Sipping* → `nosing` / `sipping`
  directly (no splitting needed). `intro` empty.
- `### 💭 Comments` → `comments` (several paragraphs joined with `<br><br>`).
- A table: labels Deliciousness / Fun factor / Value for money / **Punchline**, then the values in
  the same order (the sheet prints all labels first, then all values). Optionally a big ❤️
  paragraph below the table. Map to `stoplight-2024`, see §5.
- **The sheet's "grade labels (bold text)" line is wrong for this format**: it pairs "Punchline"
  with the first row of dots. Read the rows from the Text block.
- Seen from 2025-01 to 2025-06 (batch of 10, ported 2026-12-25). Variations:
  - Value can be "(not considered)" / "(no judgment)" / "(not assessed)" → `value: ""`. Table rows can
    be shifted (Glen Albyn: dots in the value row, "(not considered)" in the punchline row).
  - The fourth label can be "Final impression" instead of "Punchline" → still `punchline:`. A stray
    line above the table ("Fun to try") → `mark:`.
  - A heading's "(year)" isn't always the vintage: it can be the bottling year (Glen Albyn 15yo "(1996)").
  - A block may lack the 🪵/🔆 lines.
  - Seen from 2024-10 too (batch of 6, ported 2026-12-29). Headings can hold copy-paste leftovers (Brora 35yo
    had the 34yo's ABV; Glenfarclas 10yo was headed 12yo): compare with the WB page. *Before reveal* can sit
    inline ("Before reveal: …"). The value row can be ⚫⚫⚫ for unavailable bottles: copied verbatim.
  - Seen from 2024-09 too (batch of 8, ported 2026-12-29). The fourth label can be "Verdict" or "In a nutshell"
    → `punchline:`; *Sipping* can be *Drinking*; comments can be "Thoughts"/"Reflections". Blind tasting notes can
    be unlabelled paragraphs (nose / palate / finish; the finish goes into `sipping`).
  - A bottle without a WB link (the cognacs) lands in a PROSE section of the sheet, as in §3.4.
  - Blind variant (WC calendar, Black Friday): "💭 Comments" with italic *Before reveal* / *After reveal*.

### 3.3 "Bullet spec line / Nosing / Sipping / Overall" format (seen 2025-06, Glen Elgin)

Variant of §3.2 a few weeks later:
- Heading `Glen Elgin • 24yo (1995) • 49.1% • Asta Morris`.
- **One spec line joined by "•"**: type • cask • [bottling info] • price/availability • `WB🔗`.
- Italic sample line ("Tasting notes from a 5cl sample bottle over two sittings") →
  `sample_context.desc` verbatim.
- Bold headings **Nosing**, **Sipping**, **Overall**; Nosing/Sipping may open with an italic
  one-line summary, kept as `<em>…</em>` inside the field. Overall → `comments`.
- Same stoplight table and optional ❤️ as §3.2.
- Seen again 2025-06 – 2025-07 (Summer Nevises, Ardnamurchan, Black Box July). Variations:
  - "Overall" can be called **Final thoughts**; it still maps to `comments`. Several paragraphs → `<br><br>`.
  - The WB link can be `[WB](…)🔗` instead of `[WB🔗](…)`.
  - A big **⭐** can sit under the table, with or without an italic label ("⭐ *Great Value*").
    Store it verbatim in `mark:` (`"⭐"`, `"⭐ Great Value"`). Only ❤️ is displayed.
  - Spec fields can be copy-paste leftovers ("Bourbon and etc casks" appears for both the
    Ardnamurchan Mezcal and the 1970s Glengoyne 8): keep with `# check!`.
  - The bottle photo can be the blog logo (`logo_v1_notext.png`) or `unknown_bottle.png`. With no
    WB image either, use `url: https://files.emilmallmin.com/unknown_bottle.png`, `source: self` (owner, 2026-12-27).
- **Blind variant** (Black Box July, 2025-07): sample line "*Blind tasting notes from a 5cl sample
  bottle*", italic *Before reveal*, then Nosing / Sipping / Overall, then italic *After reveal* + a
  short paragraph. Map: `blind: yes`, Overall → `comments.before_reveal`, After reveal →
  `comments.after_reveal` (template: "Blind stoplight" comment at the end of `reviews.yml`). The
  *Before reveal* label can be missing (HP 10): same mapping.

### 3.4 "Score bar" format (seen 2025-08 – 2025-11)

- Heading and "•" spec line as in §3.3. **Nosing** and **Sipping** are each followed by the labels
  Deliciousness / Fun factor and two bar images (`[SCORE BAR x]` in the sheet, same order); then
  **Comments**. System `multidim-2025`, see §5. An optional *Personal favourite* ❤️ → `heart: yes`.
- Blind variant (October Black Box): *Before reveal* (often missing) / *After reveal* as in §3.3.
- A bottle without a WB link lands in a PROSE section of the sheet (the Jamaican rum).
- **Comments** can also be called **Overall** or **Commentary** (2025-08). *Great Value* ⭐ under it →
  `mark: "⭐ Great Value"`.
- The sheet drops the space after an italic word (`*Very*heathery`): put it back. It isn't a typo of
  the owner's.

- **Several bottles in one review** (P C 7 8 9; owner, 2026-12-28): a real entry in `bottles.yml` per bottle, plus
  one combined entry (`port-charlotte-pc7-pc8-pc9`, name "PC7, PC8, PC9", a comment saying it isn't a real bottle)
  with only the fields they share. One review points at the combined entry. An empty age shows as "NAS".
- One *Overall* score bar instead of the four nose/sip ones → `overall:` (same post only).

### 3.5 Minimal format (seen 2025-12, Port Charlotte)

- Heading without separators, italic spec/sample lines, then unlabelled paragraphs: nose, palate,
  comments (optionally an intro line first). Ends with *Personal favourite* ❤️ / *Great Value* ⭐.
  System `onlyheart-2025`; the ⭐ goes in `mark: "⭐ Great Value"`.
- Every block has an empty, invisible link to WB 284736 (Glenrothes): template leftover, ignore it.

### 3.6 "Experience / Verdict" format (seen 2023-05 – 2023-06)

- Predecessor of §3.1: a bold heading line with the specs (`**Craigellachie 10yo** 2011 61.1% “Cask #90093” *Elixir Distillers*`),
  `⚡**Experience**` (nose and palate in one paragraph) and `⚖️**Verdict**` → `comments`, then the grade ("⭐ Quality Dram").
  `categorical-2023`. Sample and price are often only in the prose around the review.
- The sheet drops spaces next to bold text, and can glue the post's outro onto the last review (§9).
- Blind variant (2023-05-27): blocks headed "Blind Tasting Sample #1" (→ `intro`, because the texts refer to the numbers), Verdict →
  `comments.before_reveal`. The reveal is in the post's outro and stays there.

### 3.7 First symbol systems (seen 2023-05-02)

- Two short-lived systems from before the "Experience / Verdict" layout, both explained in "Thoughts on how to score" (2023-05-23):
  a symbol string (`⚖️🍷/✔️`: qualities / overall enjoyment), and "Qualities / My enjoyment / My WB score" lines. Both are stored as
  `original-2023`: `score` = the enjoyment (or the whole string), `qualities` = the Qualities line, `wb_score`.
- One comparative review can hold all bottles as unlabelled paragraphs with the grades in a list at the end (Bowmore): one
  review per bottle, the italic lead-in lines → `intro`, the list of grades dropped from the post.

## 4. Bottles (`_data/bottles.yml`)

- Key: `<distillery>-<age>-<bottler abbrev>` (MAINTAINER §3.1); for official bottlings,
  a name instead of the abbreviation (`jura-8-pure-malt`). Check the key is free.
- **Sources: the old post and the saved WB page; `#` placeholder if neither has it.** Where they disagree on a
  datum (age, ABV, vintage, …), **use WB's value by default** (owner, 2026-12-30; it used to be the post's), add a
  comment `# from WB; the old post said <value>`, and always list it in the report. Exceptions, also to be
  reported: the WB page is about another bottling (sister cask, other batch: still link its id, but keep the post's data, even if the cask numbers match), or WB's value is clearly wrong.
  The review text stays as written. Derived guesses (`vintage + age` →
  bottling year) get `# check!` or a comment, not a silent value.
- **Saved WB pages**: always look in **`agents/port_cache/wb_html/`** (pages not used yet), or in
  **`pull_info/html_done/`** if the post was already ported (owner, 2026-12-30). Once a page has been used, move it from
  the first to the second (§2 step 5). Files are named `<wb_id>.html` ; keep those names. With any other name the id
  is read from the page's canonical link, which is wrong for batch variants of official bottlings: WB points them to one main
  entry (WB246603 → 143924). The page's own "Whiskybase ID" field is right. All pages linked from the posts still unported on 2026-12-30 are saved. `old_blog.py fetch` then
  parses them with `pull_info/pull_info.py` (also usable standalone:
  `pull_info.py FILE... -o OUT`) and shows the raw WB fields plus a proposal with producer and
  bottler mapped to ids. Rerun `fetch` after the owner adds pages. Caveats:
  - WB "Distillery" can be the parent distillery (Inchmurrin → "Loch Lomond"). Use our
    producer/line id (`inchmurrin`), not the mapped one.
  - pull_info turns WB's "Added on" into `released` (marked `# check!`). That's the date the
    entry was added to WB, not a release date. Use it only if nothing better exists.
  - With a WB page you also get the real WB image URL. Use it instead of the old-blog stopgap.
- **Image**: the owner wants the WB hotlink (`static.whiskybase.com/...-big.jpg`), but
  its filename can't be derived from the WB id, and we can't fetch WB. Until the owner has run
  the bookmarklet, use the old-blog image as a stopgap:
  ```yaml
  image: # TODO: old-blog copy; replace with WB image (bookmarklet)
    url: https://duckdrams.com/wp-content/uploads/YYYY/MM/<file>
    source: old-blog
  ```
  (The sheet gives the original upload URL with the `i0.wp.com` proxy stripped; keep the
  original filename. The owner has OK'd this stopgap.) Don't leave
  `image:` with an empty `url`: `review.html` then renders a broken `<img>`.
- **No WB image at all** (no WB link in the old post, or a WB page without a photo; owner, 2026-12-29): the owner
  uploads the old-blog photo to R2. Use `url: https://files.emilmallmin.com/<filename>`, `source: self`,
  and collect the photo with `collect_images.py` (§2 step 6). The stopgap above is only for bottles whose WB image is still to come.
- Old posts sometimes link a "comparable batch" on WB. Use that id, with a comment.
- Some bottles were entered from WB before their post was ported (e.g. the 2025 ghost-safari
  ones). The sheet then says "ALREADY IN bottles.yml": compare, don't re-add.
- Elixir's range is written **`The Single Malts of Scotland`** (owner, 2026-12-24): with "The",
  plural "Malts", as on WB; sub-series stay after a dash
  (`The Single Malts of Scotland - Reserve Casks`). The advent-calendar samples use `-eld-xmas` keys.
- Official Diageo Special Releases: key `<distillery>-<age>-sr<year>` (`glen-elgin-18-sr2017`),
  `bottler:` empty, `series: Diageo Special Releases <year>`.
- No cask-number field: put the cask number in a comment on `batching:` (or in `cask:` if no
  cask type is known). WB "Size" can list several sizes ("700 ml 750 ml"): pick one, `# check!`.
- **Label-undisclosed bottles** where the post names the distillery (heading with `*`, "Secret
  Highland Distillery", "Fiddichside"): real distillery as producer, secret name in `marketing.name`,
  `marketing.undisclosed: true` (precedent `highland-21-ch`). The same goes for a distillery
  known from the bottler's clues, an alias (Williamson) or solid word of mouth. Mere guesswork → `undisclosed-<region>`
  (`undisclosed-islay`, `undisclosed-highlands`, …), region unknown too → `undisclosed-single-malt`; Irish →
  `secret-irish-single-malt`. All of these also get `marketing.undisclosed: yes`.
- **Peated or not**: only when a bottle differs from its producer's `peated:` (a peated Ben Nevis, an
  unpeated Ledaig), add `peated: yes/no` under the bottle's `production:`. Don't create a producer for it.
- A distillery's own blend or grain (Dew of Ben Nevis, Teeling Single Grain / Small Batch): a
  `kind: line` under the distillery (`parent: <id>`) with its own `class`. An independent bottler's or
  blender's own blend: a `kind: blender-line` under a `kind: blender` (`tbwc-blended-grain` → `tbwc`), with
  a short name ("TBWC Blended Grain").
- WB "Strength" can be in proof ("70 (proof)"); `pull_info.py` then keeps the string with `# check!`.
- WB sometimes files a distillery under a brand name (St. Magdalene as "Linlithgow"; the WB
  slug then says `linlithgow-…`). Use the distillery producer and mention the brand.

## 5. Reviews (`_data/reviews.yml`)

- Key = bottle key (add `-YYYY` if that bottle already has a review).
- `date:` = old post date. `post:` = new post slug (filename minus date), **not** the old
  WP slug (they differ for ~15 posts; the sheet shows the new filename).
- `market_context.availability` = the "Price and availability" line as written;
  `estimated_price` = the number in it (first/most relevant price, EUR if €).
- `sample_context.desc` = the italic sample line, without the italics. `blind: no` unless blind.
- `intro` / `nosing` / `sipping` / `comments`: **copy the owner's prose verbatim** (keep curly
  quotes). Only split, never reword. Strip the grade labels out of `comments`.
- **Typos and broken sentences** (policy widened by the owner 2026-12-25): correct anything you
  believe is a typo **or a broken sentence**, in review text and in the post body. Obvious corrections are not
  reported any more (owner, 2026-12-30); report only those where the intended meaning was unclear. Leave style, British spelling and odd but deliberate
  words (puns, punchlines) alone.
- Text in these fields is output **as raw HTML**: Markdown isn't rendered and Liquid isn't
  evaluated. **Ignore links inside review text** (owner's decision): keep the link text as plain
  text, drop the URL. Use `<em>` for italics.
- Use `>` folded scalars as the existing entries do.
- **Grade**: keep the legacy system and its label verbatim (MAINTAINER §3.5). The owner hides
  old-system scores on purpose and displays only the heart. The data is kept in the YAML anyway;
  don't flag the missing display. Mapping by date **(?)**, refine as you learn more:

  | old post date | system | example |
  |---|---|---|
  | 2023-03 – 2023-05-02 | `original-2023` (score label, `heart`, `wb_score`, `punchline`, `qualities`; §3.7) | linkwood-24-glmo-2023, tamdhu-20-hl |
  | 2023-05-20 – 2023-10-11 | `categorical-2023` | benrinnes-14-ch, jura-12, jura-30-wf |
  | 2023-10-12 → | `categorical-2023-10` (after "Revising scoring again") | bushmills-9 |
  | 2024-03 **(?)** | `march-2024` (used for the posts of 2024-03-15 and 03-24; the exact boundary is a guess) | tullibardine-15-gm |
  | 2024-04 – 2024-08-07 | `categorical-2023-10` again | springbank-10-2022 |
  | 2024-08-11 → | `stoplight-2024` (after "New stop-light scoring system") | |
  | 2025 | `onlyheart-2025`, `multidim-2025` | |

  No reviews were posted between 2023-05-02 and 05-20; the owner revamped the marks around 2023-05-15 (addendum in "Tamdhu times two").
  The scoring-explanation posts (2023-05-23, 2023-09-14, 2023-10-12, 2024-08-11) are the
  sources of truth for these. `❤️ Personal Favourite` → add `heart: yes`.
  **`stoplight-2024` fields** (2024-08 – 2025-06 at least): `deliciousness`, `fun_factor`, `value`
  as quoted dot strings copied verbatim (`"⚫🟡🟢"`; `value: ""` when the post says N/A),
  `punchline` as written, `mark: "❤️"` only when a ❤️ is shown under the table (else `mark:`
  empty). No `heart:` key (`review.html` already reads `mark`). Example: the 2025-05-31 Jury
  reviews (`glenrothes-36-twj` …). If the old review has
  no grade label at all (the owner sometimes withheld one on purpose), keep the system and leave
  `score:` empty with a comment saying why.
  **`multidim-2025` fields** (autumn 2025): `nose_deliciousness`, `nose_fun_factor`,
  `sip_deliciousness`, `sip_fun_factor`, plain numbers. The old posts show them as colour-bar images:
  `bar2_3.5.png` = 3.5, `bar2_4.png` = 4. The port sheet prints these as `[SCORE BAR 3.5]` in the
  Text block. The numbers are recorded in the YAML but deliberately not displayed (owner,
  2026-12-25). Precedent: `convalmore-20-sv-2025`.
- **New producers**: when the producer isn't in `producers.yml` (the sheet's NOTE says so), add
  a full `kind: distillery` entry in the right region section, with `category`/`class`/`region`
  strings copied from a sibling (they must match `categories.yml`). Add `owner`/`founded` only if
  you're confident, and list them in the report so the owner can check.
  - **Brand ≠ distillery** (e.g. "Piccadily (as Indri)"): a `kind: distillery` entry for the
    company/distillery plus a `kind: line` entry for the brand (`indri` → `piccadily`), as with
    `ledaig` → `tobermory`. Bottles point at the line, so the header reads "Indri …" and the
    index "Piccadily: Indri …".
  - **New World Whisky country**: add `- type: country` to `categories.yml` (World Whisky
    items; category string `World Whisky` since 2026-12-25). `make_index.py` adds it to the index and its table of contents.

## 6. The post file

- Keep the placeholder's filename and `date:`.
- **Tags**: exactly `tags: ["Old blog"]`. Drop the old WP tags entirely, no comment; the owner
  will tag posts by hand later.
- **Categories**: one, sometimes more, of: `Review`, `Blind review`, `Fairs & Festivals`,
  `Perspective`, `Travel`, `Experiment`, chosen by content (e.g. a festival post with reviews
  → `[Review, "Fairs & Festivals"]`; quote values containing `&`). A name with a space must be in
  a list, `["Blind review"]`: Jekyll splits a plain string on spaces. Mention your choice in the
  report when it isn't obvious. Post URLs are `/:year/:month/:day/:title/` (`permalink:` in
  `_config.yml`, set 2026-12-23), so categories don't affect URLs.
- **Header image**: the old featured image (named in the sheet), as
  `https://files.emilmallmin.com/<filename>`. Collect it with `collect_images.py` (§2 step 6), which also
  renames `img_<number>` files (owner, 2026-12-29; before that the owner did the renaming). Until the
  owner has uploaded it the header is broken, so remind them to upload before pushing.
- Body: prose paragraphs in Markdown, one `{% include review.html id="…" %}` per review block,
  in the old order. Drop the old per-bottle layout (heading, photo, specs); `review.html`
  renders it from the data.
- Links to old posts: use the mapping in the sheet, `{{ site.baseurl }}{% post_url <stem> %}`.
  **Only for targets that exist in `_posts/`**: a `post_url` to a missing file breaks the whole
  GitHub build. A target that is still a placeholder is fine (it links on to the old blog).
  Links with no new target keep the duckdrams.com URL.
- **Images in the body** (outside review blocks; bottle photos in review blocks are dropped,
  since `review.html` shows the bottle image). Same R2 rule as the header: write
  `https://files.emilmallmin.com/<filename>` and collect the files with `collect_images.py`. The sheet marks WP galleries (`<!-- GALLERY start/end -->`) and gives each
  image's original size.
  - **2+ images, or a WP gallery → theme gallery**, the pattern already used in published posts
    (Limburg 2025, Copenhagen). A list in the front matter, one per gallery, with a descriptive id:
    ```yaml
    fly_gallery:
      - url: https://files.emilmallmin.com/img_4578.jpeg
        image_path: https://files.emilmallmin.com/img_4578.jpeg
        alt:
        title:
    ```
    and in the body, where the images were: `{% include gallery id="fly_gallery" %}` (add
    `caption="…"` if the old post had a caption). 2 images → side by side; 3+ → thirds. Click opens
    a lightbox (`url` = full image, `image_path` = thumbnail).
  - **Single image → theme figure**: `{% include figure image_path="https://files.emilmallmin.com/<file>" alt="" caption="…" %}`
    **(?)** not yet used on this site. The alternative is a plain Markdown image `![alt](url)`,
    which works too but can't take a caption.
  - Leave `alt`/`title` empty unless the old post had them. Don't describe photos you can't see.
  - Old phone photos are often 3024×4032. Galleries load the full file as the thumbnail, so suggest
    downscaling (~1600 px) before upload.
- No Liquid examples or `{%` in notes; `agents/` is excluded from the build, but stay careful.

## 7. Running many posts (alone or with subagents)

- **You decide how to do the work** (owner, 2026-12-25). The owner may just say "here are the
  posts" and list placeholders. That is a request to port all of them by this playbook, and
  standing permission to start subagents for it. Don't ask which way to do it; say in the report
  which one you chose.
  - Fetch all the sheets first, then judge by their size and how much judgement they need.
  - **Do it yourself** when you can comfortably read all the sheets, and the formats are regular
    or already described in §3. Each subagent has to reread the docs, so a few short posts are
    cheaper alone. Example: 4 posts / 24 reviews on 2026-12-25, with one script that lifted text
    and scores from the sheets and applied each typo fix as an exact replacement that must match
    exactly once.
  - **Share the load** when there are many or long posts, or when they need a lot of separate
    judgement (nose/palate splitting, unclear bottles, no WB pages). Examples: 3 posts with 3
    subagents, 10 posts with 5.
- **With subagents**, tell them to write only to temporary files in `agents/port_cache/` (step 2
  below), to avoid I/O conflicts. Only you, the master agent, edit the project files.
- **Either way the owner gets one composite report** from you, in the chat, covering all posts
  (contents: §2 step 7). Merge the subagents' notes into it; don't pass them on one by one, and
  check their claims against the merged data first.
- `bottles.yml` and `reviews.yml` are shared, hand-edited files. Parallel agents editing them
  will conflict. **Subagent workflow (tried 2026-12-24 with 3 posts, worked well):**
  1. The supervisor runs `old_blog.py fetch` for all posts first (it takes several placeholders
     in one call since 2026-12-25), so the subagents start from finished sheets.
  2. Each subagent reads MAINTAINER/PORTER + its sheet, must not touch `_data/`, `_posts/`,
     `_pages/`, `_includes/` or the docs, and runs no generators. It writes to
     `agents/port_cache/`: `<slug>.bottles.yml`, `<slug>.reviews.yml`, `<slug>.producers.yml`,
     `<slug>.bottlers.yml` (only if needed), `<slug>.post.md`, `<slug>.notes.md` (the report,
     plus drafts for PORTER §3/§8). Each YAML entry is preceded by `# insert after: <key>`, and
     the subagent validates its YAML and key references itself.
  3. The supervisor reviews the files and merges them with **`agents/merge_port.py`** (text-level,
     comments survive):
     `merge_port.py section _data/bottles.yml "<anchor line start>" A.bottles.yml B.bottles.yml …`
     inserts the files (in date order, `# insert after` lines dropped) before the unique anchor
     line, i.e. the first key/comment of the section that follows; `merge_port.py entries
     _data/producers.yml A.producers.yml …` inserts each entry after the key named in its
     `# insert after:` line. `--dry` prints instead of writing. For section files, the subagents can
     write `# insert after: SECTION-START`; only the anchor matters. Then it runs
     check_refs / make_index / make_bookmarklet (/ distilleries.py) once, updates the docs, and
     relays the notes to the owner.
  Tell each subagent about posts going to the same spot (e.g. consecutive dates), so it knows
  the merge order. `bottles.yml` and `reviews.yml` are grouped by post in date order: give each
  post its own `#---` section comment.
- Port oldest posts first: later posts link back to earlier ones, and grading eras run in order.
- The owner's bookmarklet pass on WB can be batched: collect all `source: old-blog` bottles
  (`grep -n "source: old-blog" _data/bottles.yml`) and do them in one sitting.

## 8. Port log

| date | post | notes |
|---|---|---|
| 2026-12-23 | 2023-09-30-jura-again | Trial port. 4 bottles (jura-30-wf, jura-28-lt, jura-8-pure-malt, jura-24-mmd), 4 reviews, categorical-2023. Images from the old blog as a stopgap. Header uploaded by owner as `jura-again.jpeg`. Owner feedback afterwards → rules on typos, tags/categories, WB pages, links in review text (all above). Tags switched to `["Old blog"]`. |
| 2026-12-23 | 2023-10-08-waiter-theres-a-fly-in-my-balmenach | 4 bottles (balmenach-13-hl, -10-lt, -10-glmo, -18-dl), all from saved WB pages (WB images). New producer `balmenach`. First body gallery (2 fly photos, WP gallery → theme gallery). LT review deliberately ungraded. Old heading said Hunter Laing for the DL 18yo. |
| 2026-12-24 | 2023-10-11-three-indris | 3 bottles (indri-trini, indri-5-2017, indri-7-2015), all from saved WB pages. New producers `piccadily` (distillery) + `indri` (line); new country India in `categories.yml` and the index TOC. Two dated tastings of the Trini in one review (§3.1 variant). All three `categorical-2023` "Worthwhile and enjoyable ✔️" (post is one day before the 2023-10-12 revision). |
| 2026-12-24 | 2025-06-01-ghost-safari-colebank-dhu | Subagent port. First §3.2 format. 3 bottles already in bottles.yml (rosebank-1983-sv, coleburn-1983-sv, dallas-dhu-1981-sv; match WB), 3 reviews, stoplight-2024, no hearts. Found: `rosebank` producer lacks category/class (drops from the index). |
| 2026-12-24 | 2025-06-18-maggie | Subagent port, §3.2 format. 3 bottles (st-magdalene-1964-gm, -1981-gm, -1982-sv) from saved WB pages. ❤️ on the 1981. 1981 age 18 from the post (WB: no stated age). SV is "Linlithgow" on WB. |
| 2026-12-24 | 2025-06-21-glorious-glen-elgin | Subagent port, first §3.3 format. 2 bottles (glen-elgin-18-sr2017, glen-elgin-24-am) from saved WB pages. New producer `glen-elgin`, new bottler `asta-morris` (AM). ❤️ on the AM. Punchline "Glourious" kept verbatim. |
| 2026-12-24 | 2025-06-26-summer-nevises | Subagent port, §3.3. 3 bottles (ben-nevis-8-eld, -15-doug, -5-sv), no WB pages (old-blog images). 15yo = official single cask "bottled for Doug Humphreis" (in `marketing.name`); 5yo SV on the `ben-nevis-peated` line (since 2026-12-26: `ben-nevis` + `peated: yes`). No hearts. |
| 2026-12-24 | 2025-07-11-ardnamurchan-masters-of-the-multisensory-illusion | Subagent port, §3.3 ("Final thoughts"). 6 official bottles (ardnamurchan-ad, -ad10, -sherry-2024, -sauternes-2016, -mezcal-2017, -rum), old-blog images. New producer `ardnamurchan`. First ⭐ mark ("⭐ Great Value", AD/). |
| 2026-12-24 | 2025-07-31-black-box-july | Subagent port, §3.3 blind variant. 9 bottles/reviews, old-blog images (HP 10: none, the post showed the logo). New producers `benromach`, `raasay`, `cotswolds` + new country England (categories.yml + TOC). ❤️ Benrinnes 24 HL, ⭐ Cotswolds. Port Askaig → `undisclosed-islay`, series "Port Askaig". |
| 2026-12-24 | (the three above) | Owner saved the 18 WB pages afterwards; bottles updated from them (WB images, outturns, series, exact bottling years, cask numbers). Lesson: a WB page settles copy-paste leftovers in the post (Mezcal cask → WB value, post text in a comment). HP 10 has no image on WB either. |

| 2026-12-25 | 2025-01-11-100th-post-100-proof | Subagent port, §3.2. 3 SV "100 Proof" (linkwood-17-sv, aultmore-17-sv, craigellachie-16-sv), WB pages. New producer `aultmore`. |
| 2026-12-25 | 2025-01-25-le-ben-du-nevis | Subagent port, §3.2. 4 official (dew-of-ben-nevis-12, ben-nevis-10, ben-nevis-coire-leis, ben-nevis-traditional), WB pages. New line `dew-of-ben-nevis` (→ ben-nevis, Blended Scotch Whisky). "Core Leis" → Coire Leis. |
| 2026-12-25 | 2025-02-22-blind-black-friday | Subagent port, blind. 6 bottles, **no WB pages** (old-blog images). New bottlers `silver-seal`, `liquid-sun`. ❤️ Bowmore 30. Springbank: no age/bottler in the post. |
| 2026-12-25 | 2025-03-02-this-and-that | Subagent port. glen-garioch-14-sb (Sansibar, blind), clynelish-13-sisa (Simple Sample). New bottler `simple-sample`. "Final impression" → punchline. |
| 2026-12-25 | 2025-03-03-craigellachie-craving | Subagent port. craigellachie-11-sv, -10-eld, -16-ac, WB pages. |
| 2026-12-25 | 2025-03-08-feeling-for-teeling | Subagent port. 3 Teeling Trinity minis (teeling-single-grain-2017, -single-malt-2017, -small-batch-2017), official. New lines `teeling-single-grain`, `teeling-blend`. Body image kept. |
| 2026-12-25 | 2025-03-22-ghost-safari-long-gone-glens | Subagent port. 4 bottles, WB pages. New producers glen-flagler, glen-albyn, glenury-royal, glenugie; bottler royal-mile-whiskies. Values "(not considered)" → "". |
| 2026-12-25 | 2025-03-30-wc-sniff-sip-2025-part-2-2 | Subagent port, blind. 12 bottles (Clynelish SV no WB page, Lagavulin no WB image). New producers hercynian, arran, mannochmore, lagavulin, undisclosed-speyside; bottler sansibar. ❤️ Arran 27, Mannochmore 26, Clynelish 26, Glenfarclas 40. |
| 2026-12-25 | 2025-04-12-from-still-to-snifter-in-a-semi-century | Subagent port. springbank-18-sv, ardbeg-19-sv, caol-ila-19-fc, WB pages. New bottler `first-cask`. |
| 2026-12-25 | 2025-05-04-ghost-safari-double-kill | Subagent port. kinclaith-1966-gm, killyloch-1972-sv, WB pages. New producers kinclaith, killyloch. Links back to long-gone-glens. |
| 2026-12-25 | (the ten above) | All ten had **owner partial ports** in `_posts/` (Markdown bullets Info/Nosing/Sipping/Comments/Score, note "This post has be ported…"). Used as a second source next to the sheet; the partials were word-for-word copies apart from dropped italics/links and a few copy slips (⚫⚫⚫ for "no judgement" values). The sheet stays the main source. Combined notes: `port_cache/batch-2025-01-05.report.md`. |
| 2026-12-25 | 2025-10-22-unthematic-tasting | §3.4. 4 bottles, WB pages except the rum. First rum: new class `Rum` (Other), producer `jamaican-blended-rum`, bottler `wu-dram-clan` (joint with Flickenschild, in `series`). Rum photo is an old-blog URL (not on WB). |
| 2026-12-25 | 2025-10-31-october-black-box | §3.4 blind. 12 bottles, WB pages. New producers tamdhu, glen-moray, benriach, old-pulteney, mossburn-blended-malt, st-patricks, limestone-branch + line yellowstone (new country USA); bottlers douglas-of-drumlanrig, mossburn. ❤️ Tamdhu, Old Pulteney. Benriach deliberately unscored. |
| 2026-12-25 | 2025-11-19-another-walk-in-the-park | §3.4. 5 official Highland Parks, WB pages. |
| 2026-12-25 | 2025-12-13-port-charlotte-comes-of-age | §3.5. 3 Port Charlottes, WB pages, all ❤️, 10yo also "⭐ Great Value". |
| 2026-12-25 | (the four above) | Ported without subagents: one script lifted text and scores from the sheets, with each typo fix as an exact replacement that must match once. Kept the text verbatim cheaply. |
| 2026-12-26 | 2025-09-14-buy-or-pass | §3.4. craigellachie-15-sv, laphroaig-14-bbr ("Williamson", undisclosed). |
| 2026-12-26 | 2025-09-24-ballindallochlea | §3.4. ballindalloch-2015 (NAS), lochlea-6-2018. New producer `ballindalloch`. |
| 2026-12-26 | 2025-09-26-kleinlish | §3.4. clynelish-19-sv, -15-hl, -22-bbr ("Distilled in Sutherland", undisclosed). |
| 2026-12-26 | 2025-09-27-jurassic-pair | §3.4. jura-18, jura-10-cs, both official. |
| 2026-12-26 | 2025-10-18-whats-filling-the-stocking | §3.4. stocking-filler-21-rmw, clynelish-16-four-corners (❤️). New producer `teaninich`: the post only has a rumour, but a later review by the owner calls the Stocking Filler a Teaninich. |
| 2026-12-26 | 2025-10-20-diwali-dram | §3.4. indri-diwali-2024 (line `indri`). |
| 2026-12-26 | 2025-08-09-an-arran-analysis | §3.4 ("Overall"). Blind experiment with a results table (Markdown table) + 2 reviews: arran-10 (⭐ Great Value), arran-19-private (part of split cask 96/1306; the WB entry is Feinkost Reifferscheid's share). |
| 2026-12-26 | 2025-08-10-spirit-drink | §3.4 ("Commentary"). auld-alfords-52-tbwc, super-groovy-tb. New producers `tbwc-spirit-drink`, `thompson-bros-spirit-drink` (Other / Spirit Drink). |
| 2026-12-26 | 2025-08-24-a-walk-in-the-park | §3.4 ("Commentary"). 4 official Highland Parks. Two unfinished sentences in the Dragon Legend review were closed off. |
| 2026-12-26 | (the three above) | Ported without subagents, by script; all 8 bottles from saved WB pages. |
| 2026-12-26 | (the six from 2025-09 – 2025-10) | Ported without subagents, by script as on 2026-12-25; all 12 bottles from saved WB pages. |
| 2026-12-27 | 2025-08-31-black-box-august | §3.4 blind. 8 bottles; the two calendar samples (glentauchers-10-eld-xmas, blair-athol-11-eld-xmas) have no WB link or photo. New producers `glentauchers`, `bimber`, `glenwyvis`; bottler `best-dram`. |
| 2026-12-27 | 2025-09-03-more-tober | §3.4 ("Overall"). tobermory-23-cdus (❤️; the old post said 25yo, owner corrected it to WB's 23), -25-dr, -24-spst (a re-review: #110 in second-first-impression, not ported yet, is the same bottle). Bottlers `c-dully`, `spirit-stock`. |
| 2026-12-27 | 2025-09-08-killing-spree | §3.4. glencadam-10 (⭐ Great Value), allt-a-bhainne-15-gm (#154 in good-grog-from-gordon, not ported yet, is the same bottle), bunnahabhain-15-cm (❤️, peated), old-rhosdhu-27-dr. New producer `allt-a-bhainne`, line `old-rhosdhu` (→ loch-lomond). |
| 2026-12-27 | 2025-09-10-ghost-safari-pittyvaich-trio | §3.4. 3 bottles, new closed producer `pittyvaich`. |
| 2026-12-27 | 2025-09-12-197119781984 | §3.4. tamdhu-26-cwc, benrinnes-19-ca, miltonduff-19-sv; WB pages saved and merged afterwards. New producer `miltonduff`, bottler `creative-whisky-co`. |
| 2026-12-27 | (the five above) | Ported without subagents, by script; 19 of 21 bottles from saved WB pages. |
| 2026-12-28 | 2025-04-13-baby-blend-1 | §3.2. Emil's own vatting: `baby-blend-1-emil` (producer `home-experiment-spirit-drink`, bottler `emil`, owner's instruction). Composition table kept in the post. The comments break off mid-sentence in the old post (closed with "…"). Bottle photo is an old-blog URL. |
| 2026-12-28 | 2025-04-30-linlagnahoenean | §3.2. lindores-mcdxciv, lagg-kilmory, ardnahoe-5-inaugural, ncnean-cs-gd06 (#235 in october-black-box-nourishing-ncnean…, not ported yet, is the same bottle). New producers `lindores`, `lagg`, `ardnahoe`. |
| 2026-12-28 | 2025-05-27-black-box-may-2025 | §3.2 blind. 6 bottles. New producer `kingsbarns`. Peallach (peated Tobermory) → line `ledaig`, undisclosed. |
| 2026-12-28 | 2025-09-13-p-c-7-8-9 | §3.4, three bottles in one review (see §3.4). port-charlotte-pc7, -pc8, -pc9 + the combined entry, whose photo is an old-blog URL. |
| 2026-12-28 | (the four above) | Ported without subagents, by script; all bottles with a WB link from saved WB pages. |
| 2026-12-29 | 2024-10-27-ghost-safari-brora-port-ellen | §3.2. brora-34-sr2017, brora-35-sr2014 (both ❤️), port-ellen-21-dl (no WB id: the post links to a search over sister casks). |
| 2026-12-29 | 2024-10-30-october-black-box-nourishing-ncnean… | §3.2 blind. 4 new bottles + ncnean-cs-gd06 (review key `ncnean-cs-gd06-2024`). Dailuaine is a calendar sample (54.9%) of a cask later bottled at 54.7%. New producer `dailuaine`. |
| 2026-12-29 | 2024-11-15-sampling-the-whisky-loch | §3.2. 4 bottles from the 1980s. New producer `dalwhinnie`. |
| 2026-12-29 | 2024-11-20-belgravia-barley-from-glencraigs-farm | §3.2. springbank-11-local-barley-2022, and a second review (`springbank-13-local-barley-2024`) of the existing bottle `springbank-13-local-barley-2023`. |
| 2026-12-29 | 2024-12-08-ghost-safari-imperial-strikes-back | §3.2. Status table (Markdown table) + imperial-18-gm, imperial-24-mos (❤️). |
| 2026-12-29 | 2024-12-14-bottle-kills-of-2024 | §3.2. 5 bottles, sutherland-5-pst ❤️. New producer `undisclosed-cognac`, bottler `spheric-spirits`; the cognac has no WB link (old-blog photo). |
| 2026-12-29 | (the six above) | Ported without subagents, by script; all bottles with a WB link from saved WB pages. |
| 2026-12-29 | 2024-09-14-a-grainy-day | §3.2. 5 single grains. New producer `port-dundas`, bottler `old-friends`. |
| 2026-12-29 | 2024-09-28-the-helmsman-and-smoky-two | §3.2. bunnahabhain-stiuireadair (the old post spelled it "Stiùredair"), -toiteach-a-dha (peated). Batches unknown. |
| 2026-12-29 | 2024-09-29-the-black-box-1 | §3.2 blind. 4 bottles. New producer `torabhaig`, bottler `whisky-cellar`. |
| 2026-12-29 | 2024-10-04-vt | §3.2. 3 Vallein Tercinier cognacs without WB links (photos to R2); the 1989 ❤️. |
| 2026-12-29 | 2024-10-05-glenwinnie | §3.2. 3 Glenlossies, the 1997 Whiskymax ❤️. Calendar sample glenlossie-14-eld-xmas has no WB photo (label photo to R2). New producer `glenlossie`, bottler `whiskymax`. |
| 2026-12-29 | 2024-10-13-ghost-safari-rosebank-pittyvaich | §3.2. rosebank-8-tda, pittyvaich-12-ff. New bottler `distillers-agency`. |
| 2026-12-29 | 2024-10-19-bowies-from-three-decades | §3.2. 3 Bowmores. New bottler `qvid`. Old WP slug is `bowmore`. |
| 2026-12-29 | 2024-10-27-craigellachie-x2-again | §3.2. craigellachie-14, craigellachie-23-cr0995 (❤️). |
| 2026-12-29 | (the eight above) | Ported without subagents, by script; all bottles with a WB link from saved WB pages, then moved to `pull_info/html_done/`. |
| 2026-12-30 | 2024-07-24-revisiting-edinburgh-my-spirit-ual-home | "⚡Experience / 💡Thoughts" (§3.1) with the emoji spec lines of §3.2; `categorical-2023-10` (the grade links to that system). Travel post: 1 review (bonnington-px, WB page), 3 theme galleries + 1 plain Markdown image. New producer `bonnington`. Jetpack tiled galleries are not marked as GALLERY in the sheet: check the raw JSON for `tiled-gallery`. |
| 2026-12-30 | 2023-05-02-limburg-whisky-fair-2023 | Festival report, no reviews (the sheet's "REVIEW BLOCK: Some highlights" is prose with one WB link). 4 galleries, 7 single images as `![](url){: .align-center width="400"}` (600 for landscape; not yet seen deployed **(?)**). The sheet lists the images of such a block apart from the text: take their positions from the raw JSON. The last old gallery repeated 3 photos from just above it; dropped. |
| 2026-12-30 | 2024-04-26-three-deanies | Old layout is §3.1 (Experience / Thoughts, "Nose:/Palate:/Finish:" labels at times) with the §3.2 emoji spec lines and `categorical-2023-10`; so are all posts up to 2024-08-07 below. 3 bottles **without WB pages** (the partial port said "IN PROGRESS", so `wb-links` took it for ported); the owner saved them afterwards and the bottles were updated. New producer `deanston`, bottler `home-of-malts`. |
| 2026-12-30 | 2024-05-11-blends-in-their-40s | blend-40-mom, blend-42-mom, blend-40-tbwc. New producers `master-of-malt-blend`, `tbwc-blend`. |
| 2026-12-30 | 2024-05-29-the-jingle-malts-of-scotland | 4 undisclosed Elixir calendar samples (30 ml, no photos). glenkinchie-14-eld-xmas ❤️ (new producer `glenkinchie`). The WB ids are sister casks, not the samples: linked anyway, but all data (ABV etc.) from the post (owner). |
| 2026-12-30 | 2024-06-07-try-before-you-buy | jura-13-bnsp, croftengea-16-ac. |
| 2026-12-30 | 2024-06-08-remarkable-rocky-hill-hooch | craigellachie-13 ("⭐ Super Value"), -17, -19 (❤️). Old WP slug `prime-rocky-hill-whisky`. |
| 2026-12-30 | 2024-07-26-blend-it-up | ballantines-1960s (no WB link), white-heather-15, blend-30-mom. New producers `ballantines`, `white-heather` (line → glenallachie). |
| 2026-12-30 | 2024-07-27-birthplace-of-the-water-of-life | lindores-new-make (no WB link; line `lindores-new-make`, Other / Spirit Drink, owner), -casks-2-bourbon, -casks-str. Old WP slug `the-birthplace-of-whisky`. |
| 2026-12-30 | 2024-08-03-wiener-whisky | Travel, no reviews. 3 tiled galleries → theme galleries. |
| 2026-12-30 | 2024-08-07-son-of-a-bad-bottom | macduff-13-cm, -14-gm, -17-ca. New producer `macduff`. |
| 2026-12-30 | 2024-08-11-new-stop-light-scoring-system | Perspective, no reviews. The two scales are Markdown tables. |
| 2026-12-30 | 2024-08-14-armagnac-a-malternative | First Armagnacs, `stoplight-2024` ("Bang for the buck" = value). 3 bottles without WB links. The estate is the producer (`chateau-de-millet`, `chateau-de-gaube`, `domaine-de-rieston`), Darroze the bottler; the grape is in a comment. Old WP slug `armagnac`. |
| 2026-12-30 | 2024-08-31-bowies-and-laphies | `stoplight-2024`. into-the-bleak-sv (blind), cult-of-islay-33-mmd, laphroaig-28-sv ("Unnamed Islay", ❤️), malts-of-islay-34-mmd. New blender `murray-mcdavid` with two lines. |
| 2026-12-30 | 2024-09-04-two-tullies | tullibardine-10-1990s, tullibardine-4-mmd. |
| 2026-12-30 | (the 13 above) | Ported without subagents, by script; 25 images in `r2_upload/`. |
| 2026-12-30 | 2024-01-12-the-newbies-part-i | holyrood-arrival, glenwyvis-3-2019, roseisle-12-sr2023, torabhaig-2017. New producer `holyrood`. Body graph kept. |
| 2026-12-30 | 2024-01-26-the-girl-with-the-clarinet-first-tune | ben-nevis-24-bwh. |
| 2026-12-30 | 2024-01-27-the-departed | rosebank-16-gm, banff-20-sv, glen-mhor-33-dt. New producer `glen-mhor`. |
| 2026-12-30 | 2024-01-28-ten-more-days-of-blind-belated-christmas | Blind, 10 bottles of the Brühler calendar 2023. New bottlers `wemyss`, `global-whisky`. Whitlaw → `highland-park`, undisclosed. |
| 2026-12-30 | 2024-02-02-man-nochmore-down | mannochmore-11-eld-xmas (no WB link or photo), mannochmore-13-ch (❤️). Old WP slug `mannochmore`. |
| 2026-12-30 | 2024-02-03-leapfrog | laphroaig-12-am ("Williamson"), laphroaig-7-eld-xmas (WB id is The Nectar's bottling of the same cask at another ABV: post's data kept). Old WP slug `lefrog`. |
| 2026-12-30 | 2024-02-16-christmas-calendar-2023-second-half | Blind, 12 bottles. New producer `glenglassaugh`, bottlers `whisky-druid`, `scotch-universe`, `alba-import`. Undisclosed: Williamson, Mothership II, Speyside (M), Burnside, Cragabus (→ `undisclosed-islay`). |
| 2026-12-30 | 2024-03-15-the-newbies-pt-ii | lochlea-our-barley, harris-5-hearach, clydeside-2023, annandale-5-man-o-sword. New producers `harris`, `clydeside`, `annandale`. Progress table kept as a Markdown table. |
| 2026-12-30 | 2024-03-24-good-grog-from-gordon | tullibardine-15-gm (❤️), and a second review (`allt-a-bhainne-15-gm-2024`) of the existing bottle `allt-a-bhainne-15-gm`. |
| 2026-12-30 | 2024-04-20-the-newbies-pt-iii | eden-mill-sherry-cask, ncnean-huntress-woodland-candy, raasay-r01-1, glasgow-1770-fresh-fruity. New producer `eden-mill`. The placeholder was dated 2024-04-10; renamed to the old post's date (owner). |
| 2026-12-30 | 2024-04-12-springtime | springbank-10-2022, -15-2023, -18-2023, -21-2023. |
| 2026-12-30 | 2024-04-17-the-barn-of-the-king | kingsbarns-balcomie, -doocot, -bell-rock, -new-make (line `kingsbarns-new-make`; no WB link, no grade). |
| 2026-12-30 | 2024-04-21-glen-keith-im-vergleich | glen-keith-26-bwh, glen-keith-24-ca. |
| 2026-12-30 | 2024-04-21-missing-number-36 | blended-malt-44-spsp. New producer `spheric-blended-malt`. |
| 2026-12-30 | (the 14 above) | Ported without subagents, by script; every bottle with a WB link from saved WB pages; 17 images in `r2_upload/`. |
| 2026-12-30 | 2023-10-13-whisky-from-the-1940s | glen-grant-21-gm (the post names no bottler; WB and the label: Gordon & MacPhail, licensed). The 1940s are the seller's claim, so `vintage` is empty. |
| 2026-12-30 | 2023-10-14-catching-up-with-the-bunnas-12-18-25yo | bunnahabhain-12 ("⭐ Great value & Iconic"), -18, -25 (❤️), all official. |
| 2026-12-30 | 2023-10-14-cigar-malt | Experiment/Perspective, no reviews. |
| 2026-12-30 | 2023-10-20-bunnagain | bunnahabhain-12-eld-xmas (not on WB; header photo doubles as bottle photo; vintage from the old review index), bunnahabhain-18-ch. |
| 2026-12-30 | 2023-10-21-tamdhu-times-two-ii | tamdhu-15, tamdhu-34-dl. |
| 2026-12-30 | 2023-11-10-b-whiskies | ben-bracken-28, mr-bonds-choice-25-whdr, both `undisclosed-speyside`. New bottler `wallace-young` (`old_blog.py` had mapped its WB code W&Y to `wemyss`). |
| 2026-12-30 | 2023-11-25-blended-malts-in-a-paris-airbnb | blended-malt-17-hb (no grade in the post), supersonic-mach-3-nss, islay-journey-hl. New producers `hart-brothers-`, `north-star-`, `hunter-laing-blended-malt`; bottler `hart-brothers`. |
| 2026-12-30 | 2023-11-28-kyr | 4 Kyrö ryes; kyro-choice has no WB link or photo. New producer `kyro`. Old WP slug `kyro`. |
| 2026-12-30 | 2023-12-09-cnoc-cnoc | ancnoc-12, -24. New producer `knockdhu` + line `ancnoc`. |
| 2026-12-30 | 2023-12-10-100-celebration-with-my-friend-ben-n | ben-nevis-22-tbwc, -29-gs (❤️), -20-lt, -26-mb (❤️). New bottler `glenscoma`. The sheet drops strikethrough (`<s>`): check the raw JSON when a sentence has a doubled word. |
| 2026-12-30 | 2023-12-15-cambus-comeback-and-a-grain-surprise | cambus-30-sv (one of three possible SV bottlings, so no WB id or ABV), cambus-34-ac, blended-grain-1-emil (the owner's vatting; new producer `home-experiment-blended-grain`). |
| 2026-12-30 | 2023-12-16-the-first-of-first-impressions | jura-30-dr (❤️). |
| 2026-12-30 | 2023-12-17-catching-up-with-the-calendar-blindly | Blind. maltman-45, benrinnes-22-cm (❤️). |
| 2026-12-30 | 2023-12-19-second-first-impression | Second review (`tobermory-24-spst-2023`) of the existing bottle `tobermory-24-spst`. |
| 2026-12-30 | (the 14 above) | §3.1 format; from 2023-12-15 with ⚡Experience / 💡Thoughts and the grade shown as an image (`icon_we` = W&E, `icon_weheart` = + ❤️, `icon_westar` = + ⭐). All `categorical-2023-10`. Ported without subagents, by script; every bottle with a WB link from saved WB pages; 21 images in `r2_upload/`. |
| 2026-12-31 | 2023-05-28-craigellachie-x2 | §3.6. craigellachie-13-2022, craigellachie-10-eld-xmas (no WB link; probably the same cask as `craigellachie-10-eld`, at another ABV). |
| 2026-12-31 | 2023-06-12-dea-n-ston | §3.6. deanston-23-hl. The new make is only discussed in the prose, so it has no review. Old WP slug `deanston`. |
| 2026-12-31 | 2023-06-14-more-bow | §3.6. bowmore-25-distillers-anthology-01 (no WB link; the header photo doubles as bottle photo). |
| 2026-12-31 | 2023-07-16-glencadam-91-94 | §3.1. glencadam-27-gm, glencadam-29-gm. The 29yo's age/vintage line was a leftover from the 27yo. |
| 2026-12-31 | 2023-07-20-open-up-for-the-dornochs | §3.1. dornoch-new-make (new line; no WB link or photo, no grade), dornoch-4-cask-83, dornoch-5-cask-14. |
| 2026-12-31 | 2023-07-22-an-empire-lost | §3.1. imperial-25-eld-xmas (❤️, not on WB), and a second review (`imperial-28-gm-2023`) of the existing bottle `imperial-28-gm`. |
| 2026-12-31 | 2023-09-01-tokyo-whisky-mission | Travel, no reviews. 7 theme galleries, 46 images. |
| 2026-12-31 | 2023-09-03-dr-tobermory-and-mr-ledaig | §3.1. tobermory-12, -21-mom (❤️), -24 (❤️), ledaig-10, -16-w3, -17-eld-xmas (its WB id is a similar cask). New bottler `whisky3`: WB says "UD - bottler". |
| 2026-12-31 | 2023-09-14-a-last-tweak-to-the-scoring-system | Perspective, no reviews. Two legend lines broke off in the old post. |
| 2026-12-31 | 2023-09-16-the-beast-of-dufftown | §3.1. mortlach-14, -10-hl (❓), -12-hb, -22-spsp (❤️). Two without a grade. |
| 2026-12-31 | 2023-10-12-revising-scoring-again-whod-have-thought | Perspective, no reviews. |
| 2026-12-31 | (the 11 above) | All `categorical-2023`. Ported without subagents, by script; every bottle with a WB link from saved WB pages; 62 images in `r2_upload/`. |
| 2026-12-31 | 2023-04-20-the-islay-trip-day-1-ferry-and-bruichladdich | Travel, no reviews. 3 tiled galleries, 21 images. |
| 2026-12-31 | 2023-05-01-the-islay-trip-day-2-islay-rum-lagavulin-ardbeg-kilchoman | Travel, no reviews. 4 tiled galleries + 1 single image, 40 images. Half the headings were `h3` in the old post; all `##` now. |
| 2026-12-31 | 2023-05-02-the-islay-trip-day-3-ardnahoe-bunnahabhain-caol-ila-laphroaig-bowmore | Travel, no reviews. 5 tiled galleries + 1 single image, 40 images. The dram tally counts on from day to day (`{: start="26"}`). |
| 2026-12-31 | 2023-05-02-the-islay-trip-day-4-back-to-edinburgh-via-deanston | Travel, no reviews. 1 gallery, 4 images. |
| 2026-12-31 | 2023-05-02-bowmore-straight-from-the-source | §3.7, `original-2023`. bowmore-no-1, -12, -15, -18 (batches unknown). |
| 2026-12-31 | 2023-05-02-tamdhu-times-two | §3.7, `original-2023`. tamdhu-10-lsd, tamdhu-20-hl. New bottler `langside` (WB and the label; the post says Hunter Laing). |
| 2026-12-31 | 2023-05-23-whos-that-whisk-mon | §3.6. glenallachie-12, glenallachie-10-eld-xmas (its WB id is a sister cask). Old WP slug `whos-that-whiskemon`. |
| 2026-12-31 | 2023-05-23-a-starts-the-alphabet | §3.6. auchroisk-24-ed (new bottler `edition-spirits`), auchentoshan-24-noble-oak (❓), ardmore-23-eld-xmas (new producer `ardmore`; no WB link). Old WP slug `a`. |
| 2026-12-31 | 2023-05-23-thoughts-on-how-to-score | Perspective, no reviews. |
| 2026-12-31 | 2023-05-27-glenwood-and-link-elgin | §3.6, blind. glen-elgin-, linkwood-, deanston-13-eld-xmas (no WB links or photos). The post only reveals #1; that #2 is the Linkwood and #3 the Deanston is inferred. |
| 2026-12-31 | (the 10 above) | `categorical-2023` unless noted. Ported without subagents, by script; every bottle with a WB link from saved WB pages; 118 images in `r2_upload/`. |

## 9. Known quirks

- Placeholders whose old WP slug differs from the new filename make `fetch _posts/<file>` fail ("No old post with slug"):
  look the slug up in `status.md` and pass that instead.
- Once ported, a post whose old slug differs loses the old URL, and `status` then finds it only by its date. If several posts share the
  date it shows as MISSING: add it to `ALIASES` in `old_blog.py`.
- The sheet drops the start number of ordered lists (`<ol start="10">` in the JSON). Kramdown: `{: start="10"}` on the line after the list **(?)**.
- `status` and `wb-links` recognise a placeholder only by "will soon be ported from the old blog"; a partial port with
  another note counts as ported.

- The sheet can glue the post's outro onto the last review block's comments (Buy or pass?, Jurassic
  pair): move paragraphs about the whole post into the post body.
- A bottle whose old post has no WB link gets no WB data in the sheet, even if the owner saved its
  page. Compare the ids in `port_cache/wb_html/*.html` with the sheets, and run `pull_info.py` on any left over
  (Stocking Filler, WB 286039; Rattray Tobermory, WB 143668, whose old link was broken).
- A post slug made only of digits (`197119781984`) must be quoted in `reviews.yml: post:`; otherwise YAML
  reads a number and it doesn't match the slug.

- Three 2023-03-23 posts were ported under shorter slugs, and three posts on one date defeat the
  date fallback. `old_blog.py` maps them through its `ALIASES` table (old slug → new stem). Add
  other such cases there.
- Old internal links use the old slug; `old_blog.py` maps them through the old URL stored
  in each placeholder (exact), else through the new filename slug, else a unique date (flagged).
- WP inserts `&nbsp;` and trailing spaces; the script normalises them.
- WB pages that land in `agents/`, `agents/port_cache/` or `pull_info/` by mistake are found by `old_blog.py` too;
  it prints a note asking you to move them to `agents/port_cache/wb_html/`.
- New bottles: `batching: single-cask` / `small-batch` (hyphens) and an integer `size` (MAINTAINER §3.1).
- WB pages saved from Windows come with `<file>:Zone.Identifier` companions (download marks).
  They're harmless and ignored by the scripts (git-ignored with the rest of `port_cache/`).
- WP image filenames can be wrong (the LT Balmenach photo was named `balmenach_10_hl.jpg`). Trust
  the post text and WB, not image filenames.
- Bottler quotes (e.g. "the bottler's tasting notes: …") are someone else's text: keep their
  typos, and put them in `comments` after a `<br><br>`, with the quote in `<em>`.
