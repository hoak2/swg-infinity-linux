**English** | [Deutsch](TROUBLESHOOTING.de.md)

# Troubleshooting

## Diagnosis and test status

```bash
./bin/swg-infinity doctor
lutris -d
```

Setup state is stored in `~/.local/state/swg-infinity-linux`. Logs can contain
environment variables or other sensitive data; share only relevant lines and
remove personal data first.

On Fedora 45 with KDE/Wayland and Intel UHD 630, the launcher opened in a
separate comparison prefix using `SWG-Proton-11.0-13-patched`. With the proxy
test branch, a separate cache and manually created cache directories, the
launcher download completed and the game started. One large file was also
verified against the manifest MD5 in the proxy cache. A fresh setup and the
subsequently implemented automatic directory creation have not been tested
end to end. The test branch is not `main`.

The [diagnostic record](docs/diagnose-proxy-2026-12.md) (German) contains the
full test sequence, observations, branches and outstanding questions.

## Packages and first Lutris launch

Missing i686 OpenGL, Vulkan or GnuTLS libraries and a missing 32-bit FreeType
library can prevent startup. They were installed on the test machine. Setup
now includes FreeType for i686 and x86_64; a complete fresh-system setup
remains unverified.

Before installing dependencies, setup upgrades Fedora packages system-wide
with `dnf -y upgrade --refresh`. This aims to avoid version conflicts between
i686 and x86_64 packages; a manual Fedora update resolved such a conflict on
the test machine. If the upgrade or installation fails, setup stops. Review
the DNF error and resolve the conflict before retrying. The new automated
sequence has not yet been tested on a fresh Fedora system.

Lutris may need additional downloads on first launch. Open Lutris once and
let those finish before investigating launcher issues. Runtime components
were initially not fully initialized in the test; that does not mean this
explains every startup failure.

## White launcher window

**Cause:** The Evergreen WebView2 installation from Winetricks does not work
reliably with the launcher and can produce a white window.

**Solution:** This project uses a fixed WebView2 runtime. The path is passed
to the launcher via `WEBVIEW2_BROWSER_EXECUTABLE_FOLDER`.

The patched runner `SWG-Proton-11.0-13-patched` is a separate fix: it contains
a Wine ole32 patch (no reference held on the registered drop target) that
prevents a crash in `RevokeDragDrop` when the launcher window is closed.
The runner is based on dwproton 11.0-13, not GE-Proton. The original community
guide mentions GE-Proton 10-34, disabled fsync and the WebView2 Evergreen
bootstrapper; this project uses the patched runner and fixed runtime instead.
Do not mix these approaches without testing. A transparent launcher with
GE-Proton 10-34 in the old prefix and a working launcher in another prefix
do not establish the runner or WebView2 alone as the cause.

The Lutris configuration disables fsync and Mouse Warp Override; GPU
compositing and Vulkan are disabled only for the embedded WebView2 browser,
not the game.

## Launcher reports CDN errors when downloading the game

**Observation:** The launcher repeatedly reports `CDN_UNAVAILABLE` or
interrupted downloads. At the same time, Linux `curl`, DNS and the SWG CDN
endpoints reach the server correctly.

**Possible cause:** Under Proton, the launcher's Windows/reqwest HTTPS layer
does not always establish direct connections to the SWG CDN. This does not
rule out other causes such as write errors, missing directories or disk space.

**Fix:** `./bin/swg-infinity start` creates a local certificate authority,
trusts it in the Wine prefix and starts a local HTTPS proxy. The launcher uses
this proxy through the Windows system proxy settings. The start script stops
the proxy on exit. Download child processes may remain after an interruption;
this was observed during testing.

The local CA and its key are stored by default in
`~/.local/state/swg-infinity-linux/tls`; the CA is registered in the Wine
prefix, not installed system-wide. The proxy accepts the hosts
`updater.swginfinity.com`, `api2.swginfinity.com` and
`repo.steampowered.com`. It uses Linux `curl` for the manifest and game files,
and verifies game files against the manifest MD5 before responding.

### Repeated downloads and `curl` errors

In the original proxy, repeated requests led to three simultaneous `curl`
processes for the same `.part` file during testing. The resulting file was
larger than the size in the manifest. The exact cause of the corruption is not
conclusively established; concurrent writes are a plausible explanation for
behavior varying between machines.

The test branch serializes requests per file and uses a cache separate from
the game directory, under `~/.cache/swg-infinity-linux/proxy-game-lock-test`.
This keeps an additional copy of the files, so allow sufficient disk space.
The launcher creates its own directories in the prefix, not directories in
the proxy cache. The proxy now creates missing cache directories on demand;
this addition has not yet been tested end to end with a fresh download.

`curl: (23)` can indicate a write problem; in the test, cache directories were
missing despite sufficient disk space. `curl: (33)` occurred on a resume
attempt; a later request for byte 0 returned HTTP 206. This neither proves
that every resume attempt works nor that the server generally lacks range
support.

**Fallback:** `./bin/swg-infinity sync` downloads the current manifest and all
required files with Linux `curl`. Every file is verified against the MD5 sum
given in the manifest. Files that are already valid are skipped; incomplete
files are resumed.

The command is also run automatically by `setup` and `update`:

```bash
./bin/swg-infinity sync
./bin/swg-infinity doctor
```

The files are located at:

```text
~/Games/swg-infinity/drive_c/SWG Infinity/Live
```

## Limits of the TLS fix

The local proxy avoids the direct Windows/reqwest connection to the SWG CDN. It
does not replace a future fix in the launcher/reqwest implementation. The
native sync remains available for repairs and automated installations.

## Updates

The intended update process is:

```bash
./bin/swg-infinity update
```

This updates runner, launcher, fixed WebView2 runtime and game files. The game
sync fetches the current manifest via Linux `curl`, compares the MD5 of
every file and only re-downloads new or changed files. The launcher itself can
download updates through the local TLS proxy.

If the launcher starts a game update in its UI and reports a CDN/network error,
its internal state must not be taken as proof of installation. Instead:

1. Close the launcher.
2. Run `./bin/swg-infinity sync`.
3. Run `./bin/swg-infinity doctor`.
4. Open the launcher again via `./bin/swg-infinity start`.

For a complete update including launcher and runtime, `./bin/swg-infinity
update` is the right command.

## Verification

`./bin/swg-infinity doctor` runs the game-file check only if a manifest is
already cached. `sync-game.py --check-only` first downloads the manifest
again and then checks required files by MD5; without a cached manifest,
`doctor` reports that synchronization is missing.

## Launcher too small / scaling

Ctrl + mouse wheel zooms the launcher only for the running session. The
WebView2 option `--force-device-scale-factor` has no effect because the
launcher sets the WebView2 arguments itself. The Wine DPI value helps
permanently:

```bash
./bin/swg-infinity scale 1.8
./bin/swg-infinity scale reset
```

The value (`LogPixels` in the Wine prefix) applies to launcher and game
together and also enlarges the windows. A separation is not implemented. On a
Surface Pro 9 (13" display, 2880×1920, desktop scaling 2x), where the scaling
was introduced and tested, 1.8 to 2.0 were tested as well readable; at 2.0 the
window was very large. If the launcher is still running when you change the
value, it only takes effect after the next start.

## Game too small or too large (zoom in game)

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

The launcher has its own settings for this under **Settings → Quality of Life →
Display & Scaling**:

- **Fullscreen downscale (4K monitor / TV):** The game renders at half the
  resolution and is scaled up to the screen. The interface therefore appears
  about twice as large; mouse coordinates are converted automatically.
  Recommended for 4K displays, works with DXVK. Turning it off restores the
  previous state.
- **Fullscreen downscale factor:** Divisor for the resolution. 2.0 halves it
  exactly (sharpest result), 1.5 enlarges less, 2.5 or 3.0 more.

Changes are saved immediately and apply at the next game start. Together with
`./bin/swg-infinity scale` (see above) the size can be adjusted.
