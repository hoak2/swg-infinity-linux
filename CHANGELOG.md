# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

## v2.5.0 - 2026-12-26

### Added

- New command `version` (and `make version`) prints the project version from
  `CHANGELOG.md`; `doctor` also shows it.
- New `make` target `hide-clutter`.
- `CONTRIBUTING.md`, GitHub issue templates (bug report, feature request) and
  "Support and feedback" / "Contributing" / "Development and testing" sections
  in both READMEs.
- `tests/check_docs.py` (run in CI and by `make test`) checks relative Markdown
  links and anchors, CLI/README and Makefile/README parity, and unused
  documentation images.
- README: CI, release and license badges plus a table of contents; links to
  `CHANGELOG.md` and the test plan.
- `docs/social-preview.png`: 1280×640 social preview card for GitHub (see
  `CONTRIBUTING.md` for how to upload it).

### Changed

- README (English and German): documented `hide-clutter`, the desktop entry
  and the `version` command.
- `SECURITY.md` / `SECURITY.de.md`: aligned the list of contacted hosts and
  proxy allowlist with README and `config/default.env`; vulnerability reporting
  now points to GitHub private vulnerability reporting.
- `docs/TESTPLAN.md` / `docs/TESTPLAN.de.md`: updated to v2.4.2 and added
  openSUSE Tumbleweed.
- `tests/run.sh` now also checks Python syntax and runs `tests/check_docs.py`,
  so CI covers both without extra steps.
- README (English and German): wording and formatting pass, merged the
  redundant "Security" section into "Security and privacy", aligned the
  troubleshooting rows and noted that `uninstall` also changes Steam's
  `shortcuts.vdf` (with backup).
- Local test VM configuration moved out of the repository:
  `scripts/transfer-to-vms.sh` reads `config/local-test.env` (not tracked,
  template `config/local-test.env.example`) or environment variables, which
  take precedence. `docs/TESTPLAN.md` / `docs/TESTPLAN.de.md` use placeholders
  instead of maintainer VM addresses, user and key names.
- Reduced documentation image size: the header image is WebP instead of PNG;
  optimized `steam-artwork.png` and `launcher-display-settings.png`; removed
  the unused `docs/launcher.png`.

## v2.4.2 - 2026-12-26

### Added

- New command `hide-clutter` (and `./bin/swg-infinity hide-clutter`) hides Wine's built-in helper entries (WordPad, Minesweeper, Help, Regedit, Notepad, ...) from the application menu by setting `NoDisplay=true`. User-level Wine-generated entries are edited in place; system-wide entries get a shadowing override in `~/.local/share/applications/`. Nothing is deleted.

## v2.4.1 - 2026-12-26

### Changed

- Desktop entry: refresh the GTK icon cache (`gtk-update-icon-cache`) so the new icon shows up under GNOME without a session restart.

## v2.4.0 - 2026-12-26

### Added

- Desktop entry: setup and update now create (or refresh)
  `~/.local/share/applications/swg-infinity.desktop` and install the launcher
  icon, so SWG Infinity appears in the application menu. Icon download is
  best-effort and never fails setup.
- Security documentation: new `SECURITY.md` / `SECURITY.de.md` describing the
  local TLS proxy, download verification, data and key locations, immutable
  distributions and vulnerability reporting. README links to it.

### Changed

- UMU installation is hardened: an already installed, managed copy is only
  trusted when its bytes still match the pinned `SWG_UMU_RUN_SHA256`; a
  tampered or half-written copy is reinstalled automatically. Installation
  is now atomic (temporary file + rename) and re-verified after install.
- Local TLS proxy: when switching between the Live and Test Center branches,
  a game file that already exists in the sibling branch's cache with a
  matching checksum is copied (hard-linked) locally instead of being
  downloaded again, saving bandwidth and time.
- `sync-game.py`: before downloading, reuse a matching copy found in common
  install locations, the sibling branch directory (Live <-> TC) or the proxy
  cache. Extend the search roots with the colon-separated `SWG_LOCATE_DIRS`.

## v2.3.0 - 2026-12-26

### Added

- openSUSE Tumbleweed support: the SUSE family is detected from
  `/etc/os-release` and system packages are installed with `zypper` (Lutris,
  curl, jq, Pillow, 7zip, openssl, 32-bit Mesa and Vulkan libraries, and
  more).
- Distribution detection recognizes openSUSE Tumbleweed; other SUSE-based
  distributions are detected and shown a warning.
- `install.sh` accepts SUSE-based distributions too.
- README: openSUSE Tumbleweed is listed as successfully tested, with a
  launcher screenshot.

## v2.2.0 - 2026-12-24

### Added

- README: tested systems now include CachyOS, Manjaro (KDE Plasma),
  Pop!_OS (COSMIC) and Nobara (KDE Plasma), each with a launcher
  screenshot, and a new banner image (`docs/designer.png`) at the top.

### Changed

- README: the intro no longer repeats the support claim; the supported
  systems are listed by distribution family (Debian/Ubuntu with `apt`,
  Fedora/RHEL with `dnf`/`rpm-ostree`, Arch with `pacman`).
- Troubleshooting documents the Wine/WebView2 cursor bug (WineHQ #58922):
  wrong or invisible pointer, stuck double arrow, and workarounds.
- Troubleshooting documentation explains the launcher Network Test's
  `Game Login Server: Request timed out` message as an upstream ICMP-only
  false alarm on hosts that do not answer ping.

### Fixed

- `start` stops with a clear error when the Wine prefix is missing or
  incomplete instead of failing inside `prepare-tls-proxy.py`.
- `prepare-tls-proxy.py` writes `user.reg` and `system.reg` atomically and
  preserves their permissions, and creates its state directory and private
  keys with owner-only permissions from the start.

## v2.1.0 - 2026-12-23

### Added

- **Immutable Fedora support** (Bazzite, Silverblue, Kinoite): ostree
  systems are detected and missing packages are layered with `rpm-ostree`;
  setup stops and asks for a reboot when layers were added. Tested on
  Bazzite with KDE Plasma in a VM up to the launcher UI.
- `scripts/lutris-runtime.py` installs the Lutris runtime components (DXVK,
  VKD3D-Proton, DXVK-NVAPI, D3D Extras) without the graphical Lutris
  interface.

### Fixed

- Lutris game configs are written to `~/.config/lutris` when that directory
  exists (Lutris switches to it after the first GUI start). Previously Lutris
  then reported "This game has no executable set".
- A wine runner is ensured on immutable systems (`wine-core`), so Lutris can
  start the game.
- `p7zip` is accepted as `7zip` on immutable Fedora.

## v2.0.1 - 2026-12-22

### Added

- **Arch Linux support** (experimental): the Arch family is detected from
  `/etc/os-release` and packages are installed with `pacman`, including the
  multilib 32-bit libraries; `install.sh` accepts Arch too. Tested end-to-end
  on Arch Linux with KDE Plasma in a VM.

### Changed

- License and third-party notices: the LICENSE names the copyright holder,
  the notices point to the runner build recipe and sources, and the READMEs
  state that release assets are passed on as-is (review finding #3).

### Fixed

- The ineffective WebView2 GPU arguments were removed from the Lutris
  profile: `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` never reaches the
  `msedgewebview2.exe` processes (verified on Fedora and Ubuntu), and the
  documentation now says so (review finding #12.3).
- `update` now checks and installs UMU like `setup`, so an UMU update
  reaches existing installations (finding N4).
- `uninstall` now states that UMU and the Steam runtime remain in place
  (finding N5).
- The UMU-missing test skips when the host has a system-wide UMU instead of
  failing wrongly (finding N10).

## v2.0.0 - 2026-12-22

### Added

- Debian/Ubuntu support: the distribution family is detected from
  `/etc/os-release` and packages are installed with `apt`, including the
  i386 multiarch 32-bit libraries; `install.sh` accepts both families.
  Tested end-to-end on Ubuntu 26.04 LTS (setup, launcher login and game
  start in a VM).

### Fixed

- The Proton runner is extracted next to its destination instead of `/tmp`,
  which is a small tmpfs on Ubuntu and caused "Disk quota exceeded".

## v1.9.2 - 2026-12-22

### Fixed

- The local TLS proxy now stays alive while the launcher runs, even when a
  Lutris window was already open and `lutris rungame` returned immediately
  (review finding #2).

## v1.9.1 - 2026-12-21

### Fixed

- Paused game downloads now resume from the already downloaded byte offset
  instead of restarting from the beginning: the proxy honours `Range`
  requests on cache misses and streams the remainder while continuing the
  cached download.

## v1.9.0 - 2026-12-21

### Added

- Test Center branch support in the local TLS proxy: `manifest-tc.json` and
  `/files/tc/` game files are served and cached like the Live branch.
- True streaming in the TLS proxy: game files are now streamed from the
  upstream to the client while being written to the cache, instead of being
  downloaded completely first.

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

## v1.8.0 - 2026-12-21

### Added

- Fedora-based distributions such as Nobara are now supported (via
  `ID_LIKE` in `/etc/os-release`). Immutable variants (Bazzite, Silverblue,
  Kinoite) and Arch-based distributions remain unsupported.

## v1.7.0 - 2026-12-21

### Fixed

- The TLS proxy now answers range requests correctly (206 with
  Content-Range, 416 with `Content-Range: bytes */size`), handles HEAD,
  URL-decodes paths and splits query strings.
- Game file and manifest downloads are serialized and atomic.
- Download URLs are validated against an allowlist and curl runs with
  timeouts and speed limits.
- Redirects are no longer followed by the proxy; all non-hop-by-hop
  headers are forwarded.
- `prepare-tls-proxy.py` validates the CA and server certificate chain
  and regenerates stale files; `set-dpi.py` creates missing sections.
- `uninstall` no longer closes Steam when no shortcut exists.
- Tests no longer read `config/local.env`.

### Added

- Loopback tests for the proxy CONNECT allowlist and path traversal.

### Removed

- Flatpak Steam support (host binaries unreachable).

### Changed

- READMEs note that Flatpak Steam is not supported.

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
