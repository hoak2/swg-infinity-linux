# Security

This document describes the security-relevant behaviour of `swg-infinity-linux`:
what it downloads, where it stores data, when it needs elevated privileges, and
how to verify a release.

## What the tool does (and does not do)

- It is a **shell/Python installer and launcher wrapper**. It does not ship its
  own game binary; it downloads the official SWG Infinity launcher from
  `updater.swginfinity.com` and runs it through a pinned Proton runner.
- It **never runs the game or the launcher as root**. Elevated privileges
  (`pkexec` / passwordless `sudo`) are used only to install system packages.
- It does not collect or transmit telemetry. Network access is limited to:
  - `updater.swginfinity.com`, `api2.swginfinity.com` and
    `cdn.swginfinity.com` (manifest, launcher updates and game files, via the
    local TLS proxy)
  - `repo.steampowered.com` (requested by the launcher through the local TLS
    proxy) and the Steam Linux Runtime downloaded by UMU
  - GitHub releases (`github.com/hoak2/swg-infinity-linux`, runner, WebView2
    and UMU assets), the Git fetch for the update prompt and the Steam icon
    (only when you use `steam-add`)

## Local TLS proxy

`scripts/tls-proxy.py` listens on `127.0.0.1:18080` only and terminates TLS
with a self-signed certificate authority generated into the state directory
(`$SWG_XDG_STATE_HOME/swg-infinity-linux/tls/`, mode `0700`). The CA key and
server key are written with mode `0600`. The proxy only forwards requests to
the allowed upstream hosts (`updater.swginfinity.com`,
`api2.swginfinity.com`, `repo.steampowered.com` and, for game file URLs from
the manifest, `cdn.swginfinity.com`); it does not relay arbitrary traffic.

The Wine prefix is configured (via `prepare-tls-proxy.py`) to trust that CA, so
the Infinity launcher's HTTPS requests are intercepted locally for caching and
resuming. Nothing leaves the machine through the proxy that would not have been
sent to `updater.swginfinity.com` directly.

If you do not want the proxy, do not run `setup`/`start`; there is no
supported "direct" mode, because the launcher expects the proxy's cache and
resume behaviour.

## Downloads and integrity checks

Every downloaded archive is verified against a pinned SHA-256 before use:

- Proton runner: `SWG_PROTON_ARCHIVE_SHA256` (and `SWG_PROTON_URL`)
- UMU launcher: `SWG_UMU_ARCHIVE_SHA256` (archive) and `SWG_UMU_RUN_SHA256` (the
  `umu-run` file inside it)
- WebView2 runtime: `SWG_WEBVIEW2_ARCHIVE_SHA256`
- The Infinity launcher: compared against the hash stored in
  `${SWG_STATE_DIR}/launcher-installed.sha256`

If a checksum does not match, setup aborts and the partial file is deleted.
Do not disable these checks. If you mirror the assets, keep the SHA-256 values
in sync or override them in `config/local.env`.

UMU is installed atomically (temporary file + rename) and re-verified after
installation; a managed copy whose bytes no longer match the pinned checksum is
reinstalled automatically.

## Data locations

| Path | Contents |
|---|---|
| `${SWG_PREFIX}` (default `~/Games/swg-infinity`) | Wine prefix, launcher, game files |
| `${SWG_XDG_STATE_HOME}/swg-infinity-linux` | TLS CA/keys, install markers, launcher hash |
| `${SWG_XDG_CACHE_HOME}/swg-infinity-linux` | Downloaded archives and game-file cache |
| `${SWG_XDG_DATA_HOME}/lutris` | Lutris database and game config |
| `~/.local/share/applications/swg-infinity.desktop` | Desktop entry (optional) |

The Wine prefix may contain credentials the Infinity launcher stores (login
tokens). Treat the prefix directory like any other game prefix: do not share it,
and use `uninstall` (which can keep or delete the prefix) when handing over a
machine.

## Immutable / atomic distributions

On Fedora Atomic, Bazzite, Silverblue and Kinoite, missing packages are layered
with `rpm-ostree`, which requires a reboot. The tool never modifies the
running system image directly; it only queues layering and stops, asking you to
reboot and re-run setup.

## Verifying a release

Releases are published as Git tags on `develop`. To verify a checkout:

```bash
cd ~/swg-infinity-linux
git log --oneline -1
git status --porcelain   # should be empty
bash tests/run.sh        # must print "All tests passed."
```

The runner and WebView2 assets are pinned by SHA-256 in `config/default.env`;
compare them against the values in the release notes before running setup on a
new machine.

## Reporting a security issue

Please do not open a public issue for a suspected vulnerability. Use GitHub's
private vulnerability reporting on the repository's "Security" tab
("Report a vulnerability") or the [support section](README.md#support-and-feedback)
for non-security questions. Include the output of
`./bin/swg-infinity version` and `./bin/swg-infinity doctor`, and the relevant
lines from `${SWG_XDG_STATE_HOME}/swg-infinity-linux/` if applicable. Do not
attach the TLS private keys (`*.key`) or the Wine prefix.