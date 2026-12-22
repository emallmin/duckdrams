# CLAUDE.md

## Shell command style

Bash commands run in a sandbox and are auto-approved, unless they contain
constructs the permission checker can't parse safely. Then the user has to
approve them by hand. Keep commands simple so they go through without a prompt:

- **No leading `cd`.** Don't write `cd dir && …` or `cd dir; …`. Use absolute
  paths, or a tool's own directory option (`git -C dir`, `pytest dir`, `grep -r … dir`).
- **No multi-line `python -c "…"`.** For anything longer than a one-liner, write
  a script to `$TMPDIR` (or the session scratchpad) and run it:
  `~/miniforge3/envs/num/bin/python $TMPDIR/check.py`. If it needs project
  imports, set `sys.path` inside the script.
- **No environment-variable prefixes** (`VAR=value cmd`). They always prompt.
  `MPLCONFIGDIR` is already set through settings; set anything else inside the
  Python script (`os.environ[...]`) instead.
- **No command or process substitution, and no shell loops.** Avoid `$(…)`,
  backticks, `<(…)`, and `for`/`while` loops. Do comparisons, diffs and
  iteration over files in a short Python script instead.
- Simple pipelines of plain commands (`grep … | head`) are fine.
- The project's Python environment is `~/miniforge3/envs/whisky/bin/python`.
