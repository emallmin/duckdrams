"""Collect old-blog images that need uploading to R2 (see agents/PORTER.md §6).

Usage (whisky env python, any cwd):

  collect_images.py YYYY/MM/<file>[=<new name>] ... [--dry]

Copies old_blog_media/YYYY/MM/<file> to agents/port_cache/r2_upload/, optionally under
a new name. The path is the one in the old upload URL (/wp-content/uploads/YYYY/MM/<file>).
Then points https://files.emilmallmin.com/<file> at the new name in _data/bottles.yml and
_posts/*.md. img_<number> files must get a new name.

All arguments are checked before anything is written. Originals are never changed.
Safe to run again with the same arguments.
"""
import filecmp
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "old_blog_media"
OUT = ROOT / "agents" / "port_cache" / "r2_upload"
R2 = "https://files.emilmallmin.com/"


def url_re(name):
    return re.compile(re.escape(R2 + name) + r"(?![\w.-])")


def main(args):
    dry = "--dry" in args
    specs = [a for a in args if a != "--dry"]
    if not specs:
        sys.exit(__doc__)
    texts = {p: p.read_bytes().decode("utf-8")
             for p in [ROOT / "_data" / "bottles.yml", *sorted((ROOT / "_posts").glob("*.md"))]}
    jobs, errors, targets = [], [], set()
    for spec in specs:
        rel, _, new = spec.partition("=")
        src = MEDIA / rel
        new = new or src.name
        dst = OUT / new
        if not src.is_file():
            errors.append(f"{rel}: not in old_blog_media/")
            continue
        if re.match(r"img_\d+", new, re.I):
            errors.append(f"{rel}: give it a descriptive name ({rel}=<new name>)")
        if not re.fullmatch(r"[\w.-]+", new, re.A) or Path(new).suffix.lower() != src.suffix.lower():
            errors.append(f"{rel}: bad new name {new!r} (letters, digits, . _ - and the same extension)")
        if new in targets or (dst.exists() and not filecmp.cmp(src, dst, shallow=False)):
            errors.append(f"{rel}: another image is already called {new}")
        if new != src.name and any(url_re(src.name).search(t) for t in texts.values()) \
                and any(url_re(new).search(t) for t in texts.values()):
            errors.append(f"{rel}: {new} is already used on the site")
        targets.add(new)
        jobs.append((src, dst))
    if errors:
        sys.exit("Nothing written:\n" + "\n".join(errors))

    changed = set()
    for src, dst in jobs:
        used = []
        for p, t in texts.items():
            t2 = url_re(src.name).sub(lambda _: R2 + dst.name, t)
            if t2 != t:
                texts[p] = t2
                changed.add(p)
            if url_re(dst.name).search(t2):
                used.append(p.name)
        print(f"{src.relative_to(MEDIA)} -> {dst.name}  used in: {', '.join(used) or 'NOTHING (check!)'}")
    if dry:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for src, dst in jobs:
        shutil.copyfile(src, dst)
    for p in changed:
        p.write_bytes(texts[p].encode("utf-8"))
    print(f"{len(jobs)} images in {OUT.relative_to(ROOT)}; edited: {', '.join(sorted(p.name for p in changed)) or 'nothing'}")


if __name__ == "__main__":
    main(sys.argv[1:])
