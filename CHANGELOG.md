# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
