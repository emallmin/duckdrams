#!/usr/bin/env python3
"""Check cross-references between the _data files.

review -> bottle, review -> post, bottle -> producer, bottle -> bottler.
Run: ~/miniforge3/envs/whisky/bin/python agents/check_refs.py   (any cwd)
"""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    return yaml.safe_load((ROOT / "_data" / f"{name}.yml").read_text(encoding="utf-8"))


reviews, bottles, producers, bottlers = load("reviews"), load("bottles"), load("producers"), load("bottlers")
posts = {f[11:-3] for f in os.listdir(ROOT / "_posts") if f.endswith(".md")}

problems = []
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

for k, p in producers.items():
    if p.get("kind") == "line" and p.get("distillery") not in producers:
        problems.append(f"producer {k}: line without valid distillery {p.get('distillery')!r}")

for k, v in bottlers.items():
    if not isinstance(v, dict) or "kind" not in v:
        problems.append(f"bottler {k}: malformed entry (indentation?)")

print("\n".join(problems) if problems else "All references OK.")
print(f"{len(problems)} problem(s)")
