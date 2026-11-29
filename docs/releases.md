# Releases

- **GitHub Releases:** every 14 days via `.github/workflows/github-release.yml`.
  The workflow validates the interval from the last release tag before
  publishing (cron alone can't express a rolling 14-day schedule).
- **PyPI:** monthly via `.github/workflows/pypi-release.yml` using
  Trusted Publishing. Only publishes versions that already have a
  GitHub release and aren't already on PyPI.

Versioning follows SemVer: MAJOR breaking, MINOR features, PATCH fixes.
Changelog entries are generated from conventional commits / manual
`CHANGELOG.md` updates.
