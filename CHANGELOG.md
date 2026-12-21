# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## v1.6.0 - 2026-12-21

### Fixed

- The local proxy CA is no longer exported into the Linux environment; only
  the Wine prefix trusts it.
- Launcher and manifest downloads no longer resume, so a stale `.part` file
  cannot corrupt them; a stuck `.part` file is retried from scratch.
- The manifest refresh falls back to the cached copy when offline.
- `steam-add` no longer overwrites existing shortcuts when the shortcut
  numbering has gaps, and `uninstall` only closes Steam when the shortcut
  exists.
- `doctor` checks `proton`, `wineserver`, the WebView2 files and UMU, and
  verifies the game files even without a cached manifest.
- `register-lutris` quotes every substituted path.
- `scale reset` removes the override again.
- The update dialog no longer interprets commit titles as markup.

### Removed

- Dead code (`wine_environment`), the unused logs directory and the unused
  `cabextract` package.

### Changed

- READMEs and the `usage` text now match the actual behavior of `update`
  and `doctor`; `setup` is listed in the command table.
- `config/local.env` is shell syntax; use `${HOME}` instead of `~`.
- NVIDIA systems need the 32-bit driver libraries (documented).

## Unreleased

### Added

- Test Center branch support in the local TLS proxy: `manifest-tc.json` and
  `/files/tc/` game files are served and cached like the Live branch.

### Fixed

- The launcher could not switch to the Test Center branch because compressed
  manifest responses lost their `Content-Encoding` header.
- Large launcher downloads are streamed through the proxy instead of being
  buffered completely in memory.
- Missing subdirectories from the manifest are created before game files are
  downloaded.
- Pausing and resuming a launcher download works again: the proxy answers
  HTTP range requests, and concurrent downloads of the same file are
  serialized so they cannot corrupt each other.

## Releasing

1. Rename `## Unreleased` to `## <version> - <date>` and add a new empty
   `## Unreleased` section.
2. Create the release. The notes for a version can be taken from this file:

```bash
notes() { awk -v heading="## $1" 'index($0, heading) == 1 {f=1; next} /^## / {f=0} f' CHANGELOG.md; }
gh release create v1.5.0 --notes-file <(notes v1.5.0)
```

Alternatively, `gh release create v1.5.0 --generate-notes` lets GitHub build
the notes from the merged pull requests.
