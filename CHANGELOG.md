# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

## v1.5.0 - 2026-12-21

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
