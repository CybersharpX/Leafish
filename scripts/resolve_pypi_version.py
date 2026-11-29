#!/usr/bin/env python3
"""Resolve which GitHub release tag should be published to PyPI.

Monthly schedule: pick the newest published GitHub release whose
version is not yet on PyPI. Manual runs may pass --input-version.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def sh(*args: str) -> str:
    return subprocess.check_output(list(args), text=True).strip()


def pypi_versions() -> set[str]:
    try:
        with urllib.request.urlopen(
            "https://pypi.org/pypi/leafish/json", timeout=15
        ) as r:
            data = json.load(r)
        return set(data.get("releases", {}).keys())
    except Exception:
        return set()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-version", default="")
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = ap.parse_args()

    published = pypi_versions()

    if args.input_version.strip():
        tag = args.input_version.strip()
        tag = tag if tag.startswith("v") else f"v{tag}"
        ver = tag.lstrip("v")
        should = ver not in published and ver not in {v.lstrip("v") for v in published}
        result = {"tag": tag, "version": ver, "should_publish": str(should).lower()}
    else:
        # Newest semver GitHub release tag not on PyPI
        tags = [
            t
            for t in sh("git", "tag", "--list", "v*").splitlines()
            if SEMVER_RE.match(t)
        ]
        tags.sort(key=lambda t: [int(x) for x in SEMVER_RE.match(t).groups()[0:3]])  # type: ignore[union-attr]
        chosen = None
        for tag in reversed(tags):
            ver = tag.lstrip("v")
            if ver not in published and f"v{ver}" not in published:
                chosen = (tag, ver)
                break
        result = {
            "tag": chosen[0] if chosen else "",
            "version": chosen[1] if chosen else "",
            "should_publish": str(chosen is not None).lower(),
        }

    print(json.dumps(result))
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as f:
            for k, v in result.items():
                f.write(f"{k}={v}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
