#!/usr/bin/env python3
"""Validate the 14-day release interval and compute the next version.

Writes should_release/version/tag to $GITHUB_OUTPUT (or stdout with
--print).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def latest_release_date() -> dt.date | None:
    """Date of the most recent semver git tag, or None."""
    tags = git("tag", "--list", "v*").splitlines()
    best: tuple[dt.date, str] | None = None
    for tag in tags:
        m = SEMVER_RE.match(tag.lstrip("v"))
        if not m:
            continue
        try:
            date = dt.datetime.fromtimestamp(
                int(git("log", "-1", "--format=%ct", tag)), tz=dt.timezone.utc
            ).date()
        except subprocess.CalledProcessError:
            continue
        if best is None or date > best[0]:
            best = (date, tag)
    return best[0] if best else None


def bump_patch(version: str) -> str:
    major, minor, patch = (int(x) for x in SEMVER_RE.match(version).groups())  # type: ignore[union-attr]
    return f"{major}.{minor}.{patch + 1}"


def next_version(current: str, explicit: str | None) -> str:
    if explicit:
        if not SEMVER_RE.match(explicit):
            raise SystemExit(f"invalid semver: {explicit}")
        return explicit
    # auto-bump: patch from latest tag, or 0.1.0 for first release
    tags = [
        t
        for t in git("tag", "--list", "v*").splitlines()
        if SEMVER_RE.match(t.lstrip("v"))
    ]
    if not tags:
        return "0.1.0"
    latest = max(tags, key=lambda t: [int(x) for x in SEMVER_RE.match(t.lstrip("v")).groups()])  # type: ignore[union-attr]
    return bump_patch(latest.lstrip("v"))


def pypi_has_version(version: str) -> bool:
    try:
        with urllib.request.urlopen(
            "https://pypi.org/pypi/leafish/json", timeout=15
        ) as r:
            data = json.load(r)
        return f"v{version}" in data.get("releases", {}) or version in data.get(
            "releases", {}
        )
    except Exception:
        return False  # if PyPI is unreachable, let the publish step decide


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-version", default="")
    ap.add_argument("--interval-days", type=int, default=14)
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--require-pypi-free", action="store_true")
    args = ap.parse_args()

    explicit = args.input_version.strip().lstrip("v") or None
    version = next_version("", explicit)
    tag = f"v{version}"

    # Tag must not already exist
    existing = set(git("tag", "--list").splitlines())
    if tag in existing and not explicit:
        version = bump_patch(version)
        tag = f"v{version}"
        if tag in existing:
            print(f"::error::cannot find a free version tag near {version}")
            return 1

    last = latest_release_date()
    today = dt.datetime.now(dt.timezone.utc).date()
    interval_ok = last is None or (today - last).days >= args.interval_days

    should = interval_ok
    if args.require_pypi_free and pypi_has_version(version):
        print(f"::notice::leafish {version} already on PyPI; skipping")
        should = False

    print(f"version={version}")
    print(f"tag={tag}")
    print(f"last_release={last}")
    print(
        f"interval_days={args.interval_days} elapsed={(today - last).days if last else 'n/a'}"
    )
    print(f"should_release={str(should).lower()}")

    if not interval_ok:
        print(f"::notice::release interval not elapsed (last={last}); skipping")

    outputs = {
        "version": version,
        "tag": tag,
        "should_release": str(should).lower(),
        "should_publish": str(should and not pypi_has_version(version)).lower(),
    }
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as f:
            for k, v in outputs.items():
                f.write(f"{k}={v}\n")
    if args.print:
        print(json.dumps(outputs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
