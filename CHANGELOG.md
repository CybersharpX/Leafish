# Changelog

All notable changes to Leafish are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/) and
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Initial framework scaffold: `Leafish.create_bot`, event dispatcher,
  lifecycle states, `BotManager`, `Behavior`/`Plugin` systems.
- Native pybind11 bridge (`leafish._native`) over Botcraft
  `SimpleBehaviourClient` with packet→event translation.
- Actions: chat, commands, dig, place_block, goto (pathfinding),
  look_at, interact/attack entity, equip, hotbar select, movement inputs.
- World/entity/inventory read APIs.
- GitHub Actions: CI, 14-day GitHub releases, monthly PyPI releases,
  dependency updates, code quality.

### Known limitations
- See `docs/BOTCRAFT_COMPATIBILITY.md`.
