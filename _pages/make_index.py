#!/usr/bin/env python3
import yaml
import pandas as pd
from pathlib import Path
from slugify import slugify

# Resolve paths relative to the repo root, so the script works from any cwd
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "_data"

def load_yaml(name):
    return yaml.safe_load((DATA_DIR / f"{name}.yml").read_text(encoding="utf-8"))


# Load Jekyll data
categories = load_yaml("categories")
reviews = load_yaml("reviews")
bottles = load_yaml("bottles")
producers = load_yaml("producers")
bottlers = load_yaml("bottlers")
posts = load_yaml("posts") if (DATA_DIR / "posts.yml").exists() else []

# Posts still in drafts/ whose reviews are left out of the index (and its counts).
# An entry stops having any effect once the post is in _posts/.
UNPUBLISHED_POSTS = {"whisky-unboxed"}

def is_hidden(review_id):
    slug = reviews[review_id].get("post")
    return slug in UNPUBLISHED_POSTS and not any(
        (REPO_ROOT / "_posts").glob(f"????-??-??-{slug}.md")
    )

# --------------------------------------------------------------------
# 1. category-class-country-region.html
# --------------------------------------------------------------------

def resolve_cccr(review_id):
    r = reviews[review_id]
    bottle = bottles[r["bottle"]]
    producer = producers[bottle["production"]["producer"]]

    def inherit(field):
        if field in producer and producer[field]:
            return producer[field]
        # line, blender-line and regional undisclosed producers inherit from their parent
        parent = producers.get(producer.get("parent"))
        return (parent or {}).get(field) or ""

    category = inherit("category")
    clazz = inherit("class")
    country = inherit("country")
    region = inherit("region")

    return category, clazz, country, region

# --------------------------------------------------------------------
# 2. review-href.html passthrough
# --------------------------------------------------------------------



def review_href(review_id):
    return (
        f"{{% assign _review_id = '{review_id}' %}}"
        f"{{%- include review-href.html id=_review_id -%}}"
    )


# --------------------------------------------------------------------
# 3. review-string.html
# --------------------------------------------------------------------

def display_producer_name(review_id):
    r = reviews[review_id]
    bottle = bottles[r["bottle"]]
    producer = producers[bottle["production"]["producer"]]

    name = producer["name"]

    if producer.get("kind") == "line":
        dist_name = distillery_name_of(review_id)
        # "Tobermory: Ledaig", but not "Teeling Whiskey Company: Teeling Whiskey Company"
        if dist_name and not name.startswith(dist_name):
            return f"{dist_name}: {name}"

    return name


def review_string(review_id):
    r = reviews[review_id]
    bottle = bottles[r["bottle"]]
    producer_name = display_producer_name(review_id)
    #producer_name = producers[bottle["production"]["producer"]]["name"]
    bottle_name = bottle["marketing"].get("name", "")
    age = bottle["maturation"].get("age")
    vintage = bottle["production"].get("vintage")
    abv = bottle["bottling"].get("abv")
    bottler = bottlers.get(bottle["bottling"]["bottler"])
    system = r["review"]["grade"]["system"]
    try:
        heart = r["review"]["grade"]["heart"]
    except:
        try:
            mark = r["review"]["grade"]["mark"].strip()
            if mark == "❤️" or mark == "❤️ Personal Favourite":
                heart = True
            else:
                heart = False
        except:
            heart = False    

    age_snippet = f"{age}yo" if age else "NAS"

    url = review_href(review_id)
    html = f'<div><a href="{url}">'

    if producer_name:
        html += f"{producer_name} "
    if bottle_name:
        html += f"\"{bottle_name}\" "
    html += age_snippet
    if vintage:
        html += f" ({vintage})"
    if abv:
        html += f" {abv}%"
    if bottler:
        html += f" <em>{bottler['name']}</em>"
    html += "</a>"
    if (r.get("sample_context") or {}).get("blind"):
        html += '<span title="Blind tasting"> ◼️</span>'
    if system == "three-tier-2026":
        score = r["review"]["grade"]["score"]
        if score in ["⁎","⁎⁎","⁎⁎⁎"]:
            html += f'<span> {score}</span>'
    elif heart:
        html += '<span style="color:LightGray;"> ♥</span>'
    html += "</div>"

    return html

# --------------------------------------------------------------------
# Helpers for Pandas table
# --------------------------------------------------------------------



def producer_name_of(review_id):
    r = reviews[review_id]
    bottle = bottles[r["bottle"]]
    return producers[bottle["production"]["producer"]]["name"]

def distillery_name_of(review_id):
    r = reviews[review_id]
    bottle = bottles[r["bottle"]]
    producer = producers[bottle["production"]["producer"]]

    if producer.get("kind") == "distillery":
        return producer["name"]

    if producer.get("kind") == "line":
        dist_id = producer.get("parent")
        if dist_id and dist_id in producers:
            return producers[dist_id]["name"]

    return None

def group_name_of(review_id):
    """Sort key that keeps a producer's reviews together: the distillery or blender,
    or for undisclosed producers their own name."""
    producer = producers[bottles[reviews[review_id]["bottle"]]["production"]["producer"]]
    if producer.get("kind") in ("line", "blender-line"):
        producer = producers.get(producer.get("parent")) or producer
    return producer["name"] or ""

def is_line(review_id):
    """True for lines and blender-lines, which are listed after the parent's own reviews."""
    producer = producers[bottles[reviews[review_id]["bottle"]]["production"]["producer"]]
    return producer.get("kind") in ("line", "blender-line")

def category_path_of(review_id):
    c, cl, country, region = resolve_cccr(review_id)

    # Find the category definition in categories.yml
    for cat in categories:
        if cat["name"] != c:
            continue

        # Loop through second-level items
        for item in cat["items"]:
            item_type = item["type"]
            item_name = item["name"]

            # Scotch/Irish/Eau-de-vie/Other: type = class
            if item_type == "class":
                if item_name == cl:
                    # If this class has regions
                    if "items" in item:
                        for sub in item["items"]:
                            if sub["type"] == "region" and sub["name"] == region:
                                return (c, cl, region)
                    # No region → class only
                    return (c, cl)

            # World Whiskey: type = country
            if item_type == "country":
                if item_name == country:
                    return (c, country)

    # Fallback (should not happen)
    return (c,)


# --------------------------------------------------------------------
# Build Pandas table
# --------------------------------------------------------------------

def build_table():
    rows = []
    for review_id in reviews:
        if is_hidden(review_id):
            continue
        dist_name = distillery_name_of(review_id)
        age = bottles[reviews[review_id]["bottle"]]["maturation"].get("age")
        display = review_string(review_id)
        producer_name = producer_name_of(review_id)
        cat_path = category_path_of(review_id)

        rows.append({
            "review_id": review_id,
            "category_path": cat_path,
            "group": group_name_of(review_id),
            "is_line": is_line(review_id),
            "has_distillery": dist_name is not None,
            "age": age,
            "age_sort_key": (0, None) if age is None else (1, age),
            "producer_name": producer_name,
            "display": display,
        })

    return pd.DataFrame(rows)

# --------------------------------------------------------------------
# Sorting logic
# --------------------------------------------------------------------

def sort_reviews(df):
    return df.sort_values(
        by=[
            "has_distillery",
            "group",
            "is_line",        # the distillery's own reviews first, then line by line
            "producer_name",
            "age_sort_key",
            "display"
        ],
        ascending=[False, True, True, True, True, True]
    )

# --------------------------------------------------------------------
# Rendering with spacing between distilleries and their lines
# --------------------------------------------------------------------

def render_group(df):
    out = []
    last_producer = None
    for _, row in df.iterrows():
        current_producer = row["producer_name"]
        if last_producer is not None and current_producer != last_producer:
            out.append("<br>")
        out.append(row["display"])
        last_producer = current_producer
    return out


# --------------------------------------------------------------------
# 4. review-index.html (new Pandas-based version) and its table of contents
# --------------------------------------------------------------------

def render_toc(toc):
    """Markdown table of contents with the number of reviews under each heading.
    toc: nested list of {name, id, count, items}, in heading order."""
    def link(node):
        return f"[{node['name']}](#{node['id']}) ({node['count']})"

    def inline(nodes):
        return ", ".join(link(n) for n in nodes)

    # The blank line is needed for Markdown to start the list
    lines = [f"Total reviews: {sum(cat['count'] for cat in toc)}", ""]
    for cat in toc:
        lines.append(f"- {link(cat)}")
        if any(item["items"] for item in cat["items"]):
            # Classes with regions: one line per class
            for item in cat["items"]:
                lines.append(f"  - {link(item)}")
                if item["items"]:
                    lines.append(f"    - {inline(item['items'])}")
        else:
            lines.append(f"  - {inline(cat['items'])}")
    return "\n".join(lines) + "\n"


def generate_index():
    """Return (index HTML, table of contents Markdown)."""
    table = build_table()
    out = []
    out.append('<div class="review-index">')

    # Heading ids must be unique (Scotch and Irish both have "Single Malt", ...).
    # The first use keeps the plain slug; later ones get the parent's slug as prefix,
    # e.g. "irish-whiskey-single-malt".
    used_ids = set()

    def heading_id(name, parent):
        hid = slugify(name)
        if hid in used_ids:
            hid = f"{slugify(parent)}-{hid}"
        used_ids.add(hid)
        return hid

    toc = []

    def add_heading(level, name, parent, siblings):
        node = {"name": name, "id": heading_id(name, parent), "count": 0, "items": []}
        siblings.append(node)
        out.append(f'<h{level} id="{node["id"]}">{name}</h{level}>')
        return node

    for category in categories:
        cat_name = category["name"]
        cat_node = add_heading(2, cat_name, "", toc)

        for item in category["items"]:
            item_name = item["name"]
            item_node = add_heading(3, item_name, cat_name, cat_node["items"])

            if "items" in item:
                for subitem in item["items"]:
                    sub_name = subitem["name"]
                    sub_node = add_heading(4, sub_name, item_name, item_node["items"])

                    subset = table[
                        table["category_path"] == (cat_name, item_name, sub_name)
                    ]
                    sorted_subset = sort_reviews(subset)
                    out.extend(render_group(sorted_subset))
                    sub_node["count"] = len(subset)
                    item_node["count"] += len(subset)

            else:
                subset = table[
                    table["category_path"] == (cat_name, item_name)
                ]
                sorted_subset = sort_reviews(subset)
                out.extend(render_group(sorted_subset))
                item_node["count"] = len(subset)

            cat_node["count"] += item_node["count"]

    out.append("</div>")
    return "\n".join(out), render_toc(toc)

# --------------------------------------------------------------------
# 5. Write output files
# --------------------------------------------------------------------

OUTPUT = REPO_ROOT / "_includes" / "review-index.html"
TOC_OUTPUT = REPO_ROOT / "_includes" / "review-index-toc.md"
index_html, toc_md = generate_index()
OUTPUT.write_text(index_html, encoding="utf-8")
TOC_OUTPUT.write_text(toc_md, encoding="utf-8")
print(f"Wrote {OUTPUT}")
print(f"Wrote {TOC_OUTPUT}")
