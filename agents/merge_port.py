"""Merge subagent port proposals (agents/port_cache/<slug>.*.yml) into _data/*.yml.

Text-level insertion (never round-trips YAML, so comments survive).

Usage:
  merge_port.py section TARGET ANCHOR FILE...
      Concatenate FILEs (dropping '# insert after:' lines) and insert the result
      right before the unique line that starts with ANCHOR in TARGET.
  merge_port.py entries TARGET FILE...
      Each entry in FILE is preceded by '# insert after: <key>'. Insert each
      entry after the end of top-level entry <key> in TARGET (the end is the
      next column-0 line that is not blank, minus trailing blank lines).
Add --dry to print instead of writing.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARK = re.compile(r"^# insert after:\s*(\S+)\s*$")


def strip_marks(text):
    return "".join(l for l in text.splitlines(True) if not MARK.match(l))


def read_block(path):
    t = strip_marks(Path(path).read_text(encoding="utf-8")).strip("\n")
    return t + "\n"


def section(target, anchor, files, dry):
    lines = target.read_text(encoding="utf-8").splitlines(True)
    hits = [i for i, l in enumerate(lines) if l.startswith(anchor)]
    if len(hits) != 1:
        sys.exit(f"anchor {anchor!r} found {len(hits)}x in {target}")
    blob = "\n".join(read_block(f) for f in files) + "\n"
    new = lines[: hits[0]] + [blob] + lines[hits[0]:]
    out(target, "".join(new), dry)


def split_entries(path):
    """Yield (after_key, text) pairs."""
    cur_key, buf = None, []
    for l in Path(path).read_text(encoding="utf-8").splitlines(True):
        m = MARK.match(l)
        if m:
            if cur_key is not None:
                yield cur_key, "".join(buf).strip("\n") + "\n"
            cur_key, buf = m.group(1), []
        elif cur_key is not None:
            buf.append(l)
    if cur_key is not None:
        yield cur_key, "".join(buf).strip("\n") + "\n"


def entries(target, files, dry):
    text = target.read_text(encoding="utf-8")
    for f in files:
        for key, block in split_entries(f):
            lines = text.splitlines(True)
            hits = [i for i, l in enumerate(lines) if re.match(rf"^{re.escape(key)}:", l)]
            if len(hits) != 1:
                sys.exit(f"key {key!r} found {len(hits)}x in {target}")
            j = hits[0] + 1
            while j < len(lines) and not re.match(r"^[^\s]", lines[j]):
                j += 1
            k = j
            while k > hits[0] + 1 and lines[k - 1].strip() == "":
                k -= 1
            new = lines[:k] + ["\n", block] + lines[k:]
            text = "".join(new)
    out(target, text, dry)


def out(target, text, dry):
    if dry:
        print(text)
    else:
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target}")


def main(argv):
    dry = "--dry" in argv
    argv = [a for a in argv if a != "--dry"]
    mode, target = argv[0], REPO / argv[1]
    if mode == "section":
        section(target, argv[2], argv[3:], dry)
    elif mode == "entries":
        entries(target, argv[2:], dry)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
