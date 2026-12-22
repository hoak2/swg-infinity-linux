# Steam Deck support and the patched Proton runner

This project does not support the Steam Deck (Arch-based, immutable, Steam
possibly running as Flatpak). The independent project
[Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
covers that case with a Steam Deck installer and its own patched Proton build.
This document records how it solves the problem and how its runner is built,
so we do not have to rediscover it.

Checked on 2026-12-22 against the upstream `main` branch
(`VERSION` `0.0.1a`, MIT license).

## How the Steam Deck installation works

Unlike this project (Lutris), it integrates everything through Steam:

1. `install.sh` (run from Desktop Mode) downloads the release assets
   `SWG-Proton-1-test1.tar.xz` and `WebView2-Fixed-151.0.4129.107-x64.zip`,
   verifies both against hardcoded SHA-256 sums and fetches
   `install-deck.sh` and `steam-shortcut.py` from `main`.
   Large assets are published as split parts (`runner.part.00`…,
   `webview.part.00`…) and concatenated when the single asset is too large.
2. `install-deck.sh` stops Steam completely, then installs:
   - the runner to `~/.steam/root/compatibilitytools.d/SWG-Proton-1-test1`
     (with `compatibilitytool.vdf` and an executable `proton`),
   - WebView2 to `~/.local/share/swg-infinity/webview2-fixed`,
   - the official launcher installer from
     `https://updater.swginfinity.com/api/v2/launcher/download` to
     `~/.local/share/swg-infinity/Infinity-Launcher-Setup.exe`.
3. It creates a Steam shortcut (fixed app id `3680833707`) in
   `userdata/<id>/config/shortcuts.vdf` and maps the app id to the runner in
   Steam's `config/config.vdf`, with a timestamped backup of both files.
4. Phase 1: Steam starts the official launcher setup
   (`installer_options="WAYLAND_DISPLAY= %command% /D=C:\\SWGInfinity"`).
   The user completes it and closes it.
5. Phase 2: the script finds `infinity-launcher.exe` in
   `steamapps/compatdata/<appid>/pfx/drive_c/SWGInfinity/`, rewrites the
   shortcut to point at it and sets the final launch options:

   ```
   ENABLE_GAMESCOPE_WSI=0 WAYLAND_DISPLAY= \
   WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--disable-gpu --disable-gpu-compositing --disable-features=Vulkan" \
   WEBVIEW2_BROWSER_EXECUTABLE_FOLDER="Z:\home\deck\.local\share\swg-infinity\webview2-fixed" \
   WINEDLLOVERRIDES="mscoree,mshtml=" %command%
   ```

   After that the game is started from Gaming Mode.

Notable differences to this project:

| | swg-infinity-linux | SWG-infinity-proton |
| --- | --- | --- |
| Game management | Lutris (`pga.db` + YAML) | Steam shortcut + `%command%` |
| Target | Fedora 45 (GNOME/KDE) | Steam Deck (Arch, Gaming Mode) |
| Runner | Release asset `SWG-Proton-11.0-13-patched` | Self-built `SWG-Proton-1-test1` |
| WebView2 | 151.0.7922.174 | 151.0.4129.107 |
| Proxy | Local TLS proxy on `127.0.0.1:18080` | None (direct) |

Their launch options use the same WebView2 arguments as our Lutris profile –
independent corroboration that these are the established workaround, although
their actual effect is still not proven (review finding 12.3).
`WINEDLLOVERRIDES="mscoree,mshtml="` is Deck-specific extra hardening.

## How the runner is built (`build.sh`)

It is a reproducible dwproton build in a container:

- Base: `https://github.com/dawn-winery/dwproton-mirror.git`, branch
  `dwproton/11.0-13`, pinned to commit `c3d17566e1bd15aa47537390fc99402782f50e3f`,
  Wine submodule pinned to `299693a0002d839eac479514b4ef44de19bf73a9`.
- The only patch is
  `patches/0001-ole32-weak-ref-for-registered-droptarget.patch`
  (copied to `patches/wine/9999-swg-ole32-weak-droptarget.patch`; dwproton's
  Makefile applies every `patches/wine/*.patch` automatically).
- Steps:
  1. Shallow clone with blob filter, checkout the pinned base commit and
     verify the hash.
  2. `git submodule update --init --depth 1 wine`, verify the Wine commit,
     then `git apply --check` the patch before initializing all other
     submodules.
  3. `configure.sh --build-name=SWG-Proton-1-test1 --container-engine=... \
     --enable-ccache --without-tts`.
  4. `make -j redist` (Docker/Podman), reuse the upstream archive if the
     redist already exists (`FORCE_REBUILD=1` to rebuild).
  5. Copy `SWG-Proton-1-test1.tar.xz` to `dist/`, write `.sha256` and a
     `build-info.txt` with base branch/commit, Wine commit, patch hash and
     archive hash.

### The ole32 patch

`RegisterDragDrop()` in Wine takes a reference on the caller's `IDropTarget`
and stores it as a window property; `RevokeDragDrop()` releases it again.
Windows does neither – the property is a weak, non-owning pointer – so
applications may free the drop target before revoking it. The Infinity
Launcher (Tauri/WebView2) does exactly that, and Wine then crashes in
`RevokeDragDrop` while reading the vtable of freed memory. The patch removes
the `AddRef`/`Release` pair to match Windows semantics. This is the same
`RevokeDragDrop` fix that our test plan mentions for the launcher.

## What we can take from it

- If the runner ever has to be rebuilt or updated, this `build.sh` is the
  reference for a reproducible dwproton build with a pinned base and patch.
- The Steam-only integration is the model for a Deck/Gaming Mode setup
  without Lutris.
- Their WebView2 arguments match ours (see finding 12.3).
