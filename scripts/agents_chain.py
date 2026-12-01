#!/usr/bin/env python3
"""Show which AGENTS.md files Codex CLI would load for a directory, in order, and warn
about common problems (empty files, shadowed files, size over the byte limit).

It mirrors the discovery rules documented for Codex at the time of writing:
  1. Global: $CODEX_HOME (default ~/.codex): AGENTS.override.md if present and non-empty,
     else AGENTS.md. Only the first non-empty file at this level is used.
  2. Project: from the project root (Git root) down to the working directory. In each
     directory, the first non-empty file among AGENTS.override.md, AGENTS.md and any
     fallback names is used.
  3. Files are concatenated root-first; loading stops once the combined size reaches
     project_doc_max_bytes (32 KiB by default).
Codex itself is the source of truth; use this to sanity-check a repository layout.

    python3 scripts/agents_chain.py [DIR] [--fallback TEAM_GUIDE.md] [--max-bytes 32768]
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

DEFAULT_MAX_BYTES = 32 * 1024


@dataclass
class Entry:
    path: str
    scope: str            # "global" or "project"
    size: int
    shadowed: List[str] = field(default_factory=list)  # other candidate files ignored in that dir
    truncated: bool = False


def find_project_root(start: str) -> Optional[str]:
    d = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def _nonempty(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            return bool(f.read().strip())
    except OSError:
        return False


def _pick(directory: str, names: Sequence[str]):
    present = [n for n in names if os.path.isfile(os.path.join(directory, n))]
    chosen = next((n for n in present if _nonempty(os.path.join(directory, n))), None)
    shadowed = [n for n in present if n != chosen]
    return chosen, shadowed


def discover(cwd: str, codex_home: Optional[str] = None, fallbacks: Sequence[str] = (),
             max_bytes: int = DEFAULT_MAX_BYTES) -> List[Entry]:
    cwd = os.path.abspath(cwd)
    codex_home = codex_home or os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
    entries: List[Entry] = []

    chosen, shadowed = _pick(codex_home, ["AGENTS.override.md", "AGENTS.md"])
    if chosen:
        p = os.path.join(codex_home, chosen)
        entries.append(Entry(p, "global", os.path.getsize(p), shadowed))

    root = find_project_root(cwd)
    if root is None:
        dirs = [cwd]
    else:
        rel = os.path.relpath(cwd, root)
        parts = [] if rel == "." else rel.split(os.sep)
        dirs = [root] + [os.path.join(root, *parts[: i + 1]) for i in range(len(parts))]
    names = ["AGENTS.override.md", "AGENTS.md", *fallbacks]
    for d in dirs:
        chosen, shadowed = _pick(d, names)
        if chosen:
            p = os.path.join(d, chosen)
            entries.append(Entry(p, "project", os.path.getsize(p), shadowed))

    total = 0
    for e in entries:
        if e.scope == "project":
            if total >= max_bytes:
                e.truncated = True
            total += e.size
    return entries


def report(entries: List[Entry], max_bytes: int) -> str:
    if not entries:
        return "No instruction files found. Run /init in Codex to scaffold an AGENTS.md."
    lines = ["Load order (later files take precedence):"]
    total = 0
    for i, e in enumerate(entries, 1):
        flag = "  [SKIPPED: byte limit reached]" if e.truncated else ""
        lines.append(f"  {i}. [{e.scope}] {e.path} ({e.size} bytes){flag}")
        for s in e.shadowed:
            lines.append(f"       note: {s} in the same folder is ignored")
        if e.scope == "project":
            total += e.size
    lines.append(f"Project instructions total: {total} bytes (limit {max_bytes}).")
    if total > max_bytes:
        lines.append("WARNING: over the limit; later (more specific) files may be cut. "
                     "Shorten files or raise project_doc_max_bytes.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Show the AGENTS.md chain Codex would load.")
    ap.add_argument("dir", nargs="?", default=".")
    ap.add_argument("--codex-home")
    ap.add_argument("--fallback", action="append", default=[], help="extra filename (project_doc_fallback_filenames)")
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    a = ap.parse_args(argv)
    entries = discover(a.dir, a.codex_home, a.fallback, a.max_bytes)
    print(report(entries, a.max_bytes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
