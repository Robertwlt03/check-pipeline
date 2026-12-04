<p align="center">
  <img src="assets/banner-changelog.svg" alt="Changelog: every release of check-pipeline, newest first." width="100%">
</p>

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `check-pipeline version`: the next version from the commits since the last release tag, the
  changes under the changelog's headings, and on request the number in `pyproject.toml`,
  `package.json` and `Info.plist`. It only runs when you start it, never as a step.

## [0.1.0] - 2026-12-01

### Added

- `check-pipeline` with 23 built-in steps, taken from storage-manager and made project-neutral.
- `check-pipeline.toml`: file lists, steps, groups, and the rules of each check (architecture,
  promises, coverage, disk access, translations, scripts, commits, language terms).
- `[commands.<name>]` for any tool and `[custom.<name>]` for a project's own checks; both can
  replace a built-in step.
- The `samples` step: planted mistakes marked with `expect:` test every check, built-in or own.
- Annotations and a summary table on GitHub; steps that need macOS are skipped elsewhere.
- The dead-code step counts the names a library lists in `__all__` as used.

[Unreleased]: https://github.com/Robertwlt03/check-pipeline/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Robertwlt03/check-pipeline/releases/tag/v0.1.0

<p align="center">
  <img src="assets/banner-footer.svg" alt="check-pipeline, free and open source by Robert Walter" width="480">
</p>
