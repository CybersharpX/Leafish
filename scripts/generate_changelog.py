#!/usr/bin/env python3
"""Generate release notes for a version from CHANGELOG.md + git log."""

from __future__ import annotations

import argparse
import re
import subprocess


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--output", default="")
    args = ap.parse_args()

    notes = [f"## Leafish v{args.version}\n"]

    # Prefer the CHANGELOG section for this version if present.
    try:
        changelog = open("CHANGELOG.md", encoding="utf-8").read()
        m = re.search(
            rf"## \[?v?{re.escape(args.version)}\]?.*?(?=\n## |\Z)", changelog, re.S
        )
        if m:
            notes.append(m.group(0).strip())
        else:
            notes.append("See CHANGELOG.md for details.\n")
    except OSError:
        notes.append("See CHANGELOG.md for details.\n")

    try:
        log = subprocess.check_output(
            ["git", "log", "--pretty=- %s", f"v{args.version}..HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if log:
            notes.append("\n### Commits since previous structure\n")
            notes.append(log)
    except Exception:
        pass

    text = "\n".join(notes) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
