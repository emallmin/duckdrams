#!/usr/bin/env python3
"""Check cross-references between the _data files.

duplicate keys (any level; PyYAML would silently keep the last copy),
review -> bottle, review -> post, bottle -> producer, bottle -> bottler,
producer kind and parent, peated values, bottler entries well-formed, post includes -> review,
review classification (category/class/region/country) matches categories.yml.
Run: ~/miniforge3/envs/whisky/bin/python agents/check_refs.py   (any cwd)
"""
import os
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
problems = []


class DupCheckLoader(yaml.SafeLoader):
    """SafeLoader that records duplicate mapping keys instead of overwriting silently."""
    filename = ""

    def construct_mapping(self, node, deep=False):
        seen = {}
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            line = key_node.start_mark.line + 1
            if key in seen:
                problems.append(f"{self.filename}: duplicate key {key!r} at lines {seen[key]} and {line}")
            else:
                seen[key] = line
        return super().construct_mapping(node, deep=deep)


def load(name):
    text = (ROOT / "_data" / f"{name}.yml").read_text(encoding="utf-8")
    loader = DupCheckLoader(text)
    loader.filename = f"{name}.yml"
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


reviews, bottles, producers, bottlers = load("reviews"), load("bottles"), load("producers"), load("bottlers")
categories = load("categories")
load("reviews_draft")  # only for the duplicate-key check
posts = {f[11:-3] for f in os.listdir(ROOT / "_posts") if f.endswith(".md")}

for k, r in reviews.items():
    if r.get("bottle") not in bottles:
        problems.append(f"review {k}: unknown bottle {r.get('bottle')!r}")
    if not r.get("post"):
        problems.append(f"review {k}: empty post")
    elif r["post"] not in posts:
        problems.append(f"review {k}: no post with slug {r['post']!r}")

for k, b in bottles.items():
    p = b["production"]["producer"]
    bt = b["bottling"]["bottler"]
    if p not in producers:
        problems.append(f"bottle {k}: unknown producer {p!r}")
    if bt and bt not in bottlers:  # empty bottler = official bottling
        problems.append(f"bottle {k}: unknown bottler {bt!r}")

    if b["production"].get("peated") not in (None, True, False):
        problems.append(f"bottle {k}: peated is {b['production']['peated']!r}, expected yes/no/empty")

# kind -> the kinds its parent may have (None = needs no parent)
PARENT_KINDS = {"distillery": None, "blender": None, "undisclosed": None,
                "line": {"distillery"}, "blender-line": {"blender"}}
for k, p in producers.items():
    kind, parent = p.get("kind"), p.get("parent")
    if kind not in PARENT_KINDS:
        problems.append(f"producer {k}: unknown kind {kind!r}")
        continue
    if "distillery" in p:
        problems.append(f"producer {k}: old field 'distillery:', use 'parent:'")
    allowed = PARENT_KINDS[kind] or ({"undisclosed"} if kind == "undisclosed" else set())
    if parent and (parent not in producers or producers[parent].get("kind") not in allowed):
        problems.append(f"producer {k}: {kind} with invalid parent {parent!r}")
    elif parent and producers[parent].get("parent"):
        problems.append(f"producer {k}: parent {parent!r} has a parent itself (only one level is inherited)")
    elif PARENT_KINDS[kind] and not parent:
        problems.append(f"producer {k}: {kind} without parent")
    if p.get("peated") not in (None, True, False):
        problems.append(f"producer {k}: peated is {p['peated']!r}, expected yes/no/empty")

for k, v in bottlers.items():
    if not isinstance(v, dict) or "kind" not in v:
        problems.append(f"bottler {k}: malformed entry (indentation?)")
    elif v["kind"] != "bottler":
        problems.append(f"bottler {k}: kind is {v['kind']!r}, expected 'bottler'")

# Classification: same inheritance as make_index.py (resolve_cccr). A string that doesn't
# match categories.yml makes the review drop out of (or misfile in) the review index.
def field(p, name):
    if p.get(name):
        return p[name]
    return (producers.get(p.get("parent")) or {}).get(name) or ""


cat_by_name = {c["name"]: c for c in categories}
bad_cccr = {}
for k, r in reviews.items():
    pid = (bottles.get(r.get("bottle")) or {}).get("production", {}).get("producer")
    if pid not in producers:
        continue  # already reported above
    p = producers[pid]
    cat, cl, country, region = (field(p, f) for f in ("category", "class", "country", "region"))
    cat_def = cat_by_name.get(cat)
    if not cat_def:
        msg = f"category {cat!r} not in categories.yml"
    else:
        items = cat_def.get("items", [])
        classes = {i["name"]: i for i in items if i["type"] == "class"}
        countries = {i["name"] for i in items if i["type"] == "country"}
        msg = None
        if classes and cl not in classes:
            msg = f"class {cl!r} not under {cat!r}"
        elif countries and country not in countries:
            msg = f"country {country!r} not under {cat!r}"
        elif classes and classes[cl].get("items"):
            regions = {i["name"] for i in classes[cl]["items"]}
            if region not in regions:
                msg = f"region {region!r} not under {cat!r} / {cl!r}"
    if msg:
        bad_cccr.setdefault((pid, msg), []).append(k)
for (pid, msg), rids in sorted(bad_cccr.items()):
    problems.append(f"producer {pid}: {msg} ({len(rids)} review(s), e.g. {rids[0]})")

# Published posts that include a review id missing from reviews.yml
include_re = re.compile(r'{%-?\s*include\s+review\.html\s+id="([^"]*)"')
for post in sorted((ROOT / "_posts").glob("*.md")):
    for rid in include_re.findall(post.read_text(encoding="utf-8")):
        if rid not in reviews:
            problems.append(f"post {post.name}: includes unknown review {rid!r}")

print("\n".join(problems) if problems else "All references OK.")
print(f"{len(problems)} problem(s)")
