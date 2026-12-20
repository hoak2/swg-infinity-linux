**English** | [Deutsch](README.de.md)

# SWG Infinity on Fedora (GNOME)

Install script to run the **SWG Infinity** launcher and game (Star Wars
Galaxies emulator) on **Linux / Fedora** with **Lutris**, **Proton** and
**WebView2**. It fixes the white launcher screen and the launcher download
errors (`CDN_UNAVAILABLE`).

This repository sets up SWG Infinity on Fedora 45 (GNOME) with Lutris. The
Infinity Launcher is a Windows program and runs here under Wine/Proton. Three
building blocks make this work reliably:

1. **Patched runner:** the pinned `SWG-Proton-11.0-13-patched` (dwproton
   11.0-13 with a Wine ole32 patch). The patch stops the launcher from
   crashing when its window is closed (`RevokeDragDrop`).
2. **Fixed WebView2 runtime:** Microsoft's Fixed Version Runtime instead of
   the Evergreen installation. This fixes the well-known white launcher screen.
3. **Local TLS proxy:** lets the launcher download its manifest, updates and
   game files itself under Proton (see [Network fix](#network-fix)). Without
   it, downloads in the launcher fail with `CDN_UNAVAILABLE`.

## Goal

After the first command, runner, Wine prefix, launcher and WebView2 are set up
and the game is registered in Lutris. After that, start the game from the
repository with `./bin/swg-infinity start`. The setup is designed to need as few
manual steps as possible and to run identically on further machines.

![Infinity Launcher on Fedora 45 on a Surface Pro 9](./docs/launcher.png)

*The Infinity Launcher running on Fedora 45 Workstation with GNOME/Wayland (Surface Pro 9, display 2880×1920 @ 2x).*

## Requirements

- Fedora 45 Workstation (GNOME), x86_64 (KDE Plasma is not tested yet)
- Internet access
- Administrator rights via Polkit (`pkexec`)
- A supported GPU with a Vulkan driver
- Lutris (setup installs UMU automatically if it is missing)

## Installation

### Quick install – one command

> [!TIP]
> **Run in a terminal:**
>
> ```bash
> curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
> ```
>
> Clones the repository to `~/swg-infinity-linux` and starts the setup. A
> password prompt appears when packages are installed. Afterwards start with
> `cd ~/swg-infinity-linux && ./bin/swg-infinity start`.

Choose a different target folder with `SWG_INSTALL_DIR=/path`. If you want to
read the script before running it, it is in [install.sh](install.sh).

### UMU

`setup` installs UMU automatically when no working `umu-run` is found: it
downloads the official UMU 1.4.4 zipapp release, verifies its SHA-256 checksum
and installs it to `~/.local/share/lutris/runtime/umu/umu-run`. On first use
(during `setup`) UMU downloads the Steam runtime (about 700 MB) into
`~/.local/share/umu`.

Fedora 45 has no `umu-launcher` package, and the RPMs attached to the UMU
release do not install there (they require an older Python ABI). For a manual
installation (offline machine or custom `SWG_UMU_RUN`), verify both SHA-256
checksums before installing:

```bash
curl -fLO https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar
# archive sha256, expected: eb590691841f7fad3fc3ad8fd5db4ccb87849fe7948e62b28ece7a4ee48cc851
sha256sum umu-launcher-1.4.4-zipapp.tar
tar -xf umu-launcher-1.4.4-zipapp.tar
# launcher sha256, expected: d0005a58602041229cc467dab03dc0c0b9e8cce09a8145b16b7683244cf17804
sha256sum umu/umu-run
install -Dm755 umu/umu-run ~/.local/bin/umu-run
```

A manual installation in `~/.local/bin` is detected automatically.

### Manual

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
./bin/swg-infinity setup
```

The setup performs these steps:

1. Installs Lutris and the required Fedora packages, including 32-bit graphics,
   Vulkan, GnuTLS and glibc libraries.
2. Downloads the patched SWG-Proton-11.0-13-patched runner and verifies its
   SHA-256 checksum.
3. Installs UMU from the official release if no working UMU is present and
   verifies its SHA-256 checksum.
4. Creates a 64-bit Wine prefix at `~/Games/swg-infinity` through UMU/Proton.
5. Downloads the current Infinity Launcher.
6. Extracts the official launcher/anti-cheat files to `C:\SWGInfinity`.
7. Downloads the fixed WebView2 runtime and verifies its SHA-256 checksum.
8. Provides the runtime at `~/.local/share/swg-infinity/webview2-fixed`.
9. Pre-downloads the SWG Live files with Linux `curl` and verifies them by MD5
   (optional, see [Network fix](#network-fix); the launcher can also do this
   itself via the proxy).
10. Registers SWG Infinity in Lutris with the tested settings.

Files are located here by default:

- Prefix: `~/Games/swg-infinity`
- SWG Proton: `~/.local/share/lutris/runners/wine/SWG-Proton-11.0-13-patched`
- Fixed WebView2 runtime: `~/.local/share/swg-infinity/webview2-fixed`
- Downloads: `~/.cache/swg-infinity-linux`
- State: `~/.local/state/swg-infinity-linux`

## Usage

The relative commands below require `cd ~/swg-infinity-linux` (or your chosen
installation directory).

```bash
./bin/swg-infinity start        # start proxy and open the launcher via Lutris
./bin/swg-infinity update       # update runner, launcher, WebView2 and game files
./bin/swg-infinity sync         # check/re-download game files with curl (fallback)
./bin/swg-infinity self-update  # update this tool via git pull
./bin/swg-infinity doctor       # check the installation
./bin/swg-infinity check        # check prerequisites only
```

### Steam integration

```bash
./bin/swg-infinity steam-add   # offers to close and restart Steam
```

Adds SWG Infinity as a non-Steam game (`bin/swg-infinity start`). Proton still
runs through Lutris; Steam only starts the script. A backup of `shortcuts.vdf`
is created. Running it again updates the entry. The repository must not be
moved afterwards.

`steam-add` also sets an icon and artwork:

- **Icon:** profile picture of `github.com/swginfinity`, downloaded when the
  shortcut is added and stored under `SWG_STATE_DIR`. The source can be changed
  with `SWG_STEAM_ICON_URL`.
- **Cover, capsule, banner:** generated from
  [docs/steam-artwork.png](docs/steam-artwork.png) (motif only, without the
  launcher menu) and written to `userdata/<id>/config/grid/`. This needs
  `python3-pillow` (installed by `setup`).

Steam has to be closed for this; if it is running, `steam-add` asks whether
it may close it (`steam -shutdown`) and starts it again afterwards. Steam cannot show a description for non-Steam
games. The images come from the launcher and from SWG Infinity and belong to
their respective rights holders.

Tested: starting through the Steam shortcut works on Fedora 45 Workstation
(GNOME/Wayland).

### Update prompt on start

![Update dialog when starting via Steam](docs/update-dialog.png)

*Example: update dialog when starting via Steam (GNOME/Wayland).*

`start` briefly checks (max. 8 seconds) whether the repository has newer
changes and asks whether to update. This also works as a Steam shortcut:
without a terminal a dialog appears (`zenity` on GNOME). Without network, with
local changes in the repository or without a way to show a dialog, the prompt
is skipped and the game starts normally. Disable it in `config/local.env` with
`SWG_AUTO_UPDATE_CHECK=false`. After an update, run `./bin/swg-infinity update`
if runner or launcher versions have changed.

### Uninstall

```bash
./bin/swg-infinity uninstall                # asks first
./bin/swg-infinity uninstall --yes          # without confirmation
./bin/swg-infinity uninstall --keep-prefix  # keep the prefix incl. game files
./bin/swg-infinity uninstall --keep-cache   # keep the download cache
```

Removes the Lutris entry, the Steam shortcut (Steam is closed and restarted), runner,
WebView2 runtime, state incl. local TLS certificates, the Wine prefix with the
game files and the download cache. The repository, `config/local.env` and
installed Fedora packages are kept. UMU and the Steam runtime are kept as well
(see [Known limitations](#known-limitations)).

The same commands are also available through `make`:

```bash
make setup
make update
make start
make sync
make doctor
make test
```

## Machine-specific settings

For a different installation path or a different Lutris data location:

```bash
cp config/local.env.example config/local.env
$EDITOR config/local.env
```

`config/local.env` is not checked into Git.

### Launcher display size

The launcher is a WebView2 (Chromium) application. Ctrl + mouse wheel changes
the zoom only for the running session. To set the size permanently, use the
Wine DPI value, which the launcher follows. The scale is **not** set by default
(default = 1.0) and can be changed at any time:

```bash
./bin/swg-infinity scale          # show the current value
./bin/swg-infinity scale 1.5      # e.g. 1.25, 1.5 or 2.0 for HiDPI displays
./bin/swg-infinity scale reset    # back to default (1.0)
```

> **Note:** The value applies to the whole Wine prefix. It therefore enlarges
> **launcher and game** together, including window sizes. A launcher-only scale
> is not provided. If you want to keep the game small, reset the value
> (`scale reset`) and adjust resolution and interface in the game options.

**Why and what it was tested on:** On a Surface Pro 9 with a 13" display at
2880×1920 (desktop scaling 2x), the launcher was barely readable at 100 %. The
scale option was introduced and all tests were run at this resolution: 2.0 was
easy to read but made the window very large, 1.8 was the best compromise. On
displays with a normal resolution (e.g. 1920×1080) you usually do not need it.

If the game is too small or too large, also adjust the options **Fullscreen
downscale (4K monitor / TV)** and **Fullscreen downscale factor** in the
launcher under **Settings → Quality of Life → Display & Scaling** (see
[TROUBLESHOOTING.md](TROUBLESHOOTING.md)).

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

The command stores the value as `SWG_LAUNCHER_SCALE` in `config/local.env`
(which can also be edited by hand). `start` shows the active value when it
starts.

`start` writes the value into the Wine prefix on startup
(`LogPixels` = 96 × scale). Without the entry the setting stays unchanged; to
reset it, set `SWG_LAUNCHER_SCALE=1.0` and start once. The Chromium option
`--force-device-scale-factor` has no effect here because the launcher sets the
WebView2 arguments itself.

## Workarounds used

- `fsync: false`
- `PROTON_NO_FSYNC=1`
- `WINEFSYNC=0`
- `MouseWarpOverride: disable`
- Fixed WebView2 runtime via `WEBVIEW2_BROWSER_EXECUTABLE_FOLDER`
- New Wine prefixes are initialized through UMU/Proton (`umu-run`); setup
  stops with an error if UMU is missing. Existing prefixes are left untouched
- Launcher UI (WebView2) with `--disable-gpu`, `--disable-gpu-compositing` and
  Vulkan disabled for the launcher's embedded browser only; the game itself
  still uses Vulkan via DXVK
- Local TLS proxy with its own CA for the launcher downloads (see
  [Network fix](#network-fix))
- Optional: native file synchronisation via Linux `curl` as a fallback

Disabling the GPU reduces mouse/rendering problems known from WebView2. If the
mouse is still offset, first check the desktop scaling (GNOME) and use the
option `Mouse Warp Override = disable` in the Lutris game profile.

## Troubleshooting

```bash
./bin/swg-infinity doctor
lutris -d
```

Logs of the launcher and of Lutris are in the respective program data folders.
The setup state is stored in `~/.local/state/swg-infinity-linux`.

## Network fix

**Problem:** The Infinity Launcher downloads through a Windows/reqwest HTTPS
layer. Under Proton it cannot connect to the SWG CDN. The launcher reports
download errors (`CDN_UNAVAILABLE`) although the servers are reachable and
`curl` works fine on Linux.

**Solution:** `./bin/swg-infinity start` starts a local proxy
([scripts/tls-proxy.py](./scripts/tls-proxy.py)) and routes the launcher
through it:

1. A local certificate authority (CA) is created and registered as trusted in
   the Wine prefix
   ([scripts/prepare-tls-proxy.py](./scripts/prepare-tls-proxy.py)). The
   private key stays local in `~/.local/state/swg-infinity-linux/tls`.
2. The Windows system proxy settings in the prefix point to `127.0.0.1:18080`.
3. The proxy intercepts only the hosts `updater.swginfinity.com`,
   `api2.swginfinity.com` and `repo.steampowered.com`. Everything else is
   forwarded unchanged.
4. The proxy downloads the manifest and game files with Linux `curl` (with
   resume and MD5 verification) and passes them on to the launcher. The
   launcher sees a normal, working download.
5. The proxy only runs while the launcher runs and is stopped afterwards.

This also makes updates directly in the launcher work. `sync` and `update`
remain as a fallback, e.g. for interrupted downloads or for pre-downloading.

**Security:** The CA is only valid in this Wine prefix and on this machine, not
in the Linux system or the browser.

More details are in [TROUBLESHOOTING.md](./TROUBLESHOOTING.md).

## Setting up a new machine

1. Clone the repository.
2. Run `./bin/swg-infinity setup`.
3. Adjust `config/local.env` if needed.
4. Run `./bin/swg-infinity sync` if `setup` was interrupted.
5. Run `./bin/swg-infinity start`.

The setup is idempotent: components that are already installed are skipped and
the launcher is only reinstalled when the download has changed.

## Update process

`./bin/swg-infinity update` performs these steps:

1. Checks and updates the patched `SWG-Proton-11.0-13-patched` runner.
2. Downloads the current Infinity Launcher; a new file only replaces the
   existing launcher installation.
3. Checks the fixed WebView2 runtime and updates it when the version changes.
4. Downloads the current SWG manifest with Linux `curl`.
5. Checks all game files by size and MD5 and only re-downloads new or changed
   files.
6. Updates the Lutris configuration and checks the whole installation.

The launcher can download updates itself through the local TLS proxy. For a
complete update of all components, `./bin/swg-infinity update` remains the
intended process. Pure game updates can be caught up with
`./bin/swg-infinity sync` if there are problems.

## Known limitations

- `update` does not install or update UMU. If UMU is missing (for example
  before creating a new prefix), run `setup` once.
- `uninstall` keeps the UMU launcher under the Lutris runtime directory,
  because Lutris may share it with other games. The Steam runtime in
  `~/.local/share/umu` (about 700 MB with the pinned runner, more if other
  Proton versions are used) and UMU's cache in `~/.cache/umu` remain as well.
  Delete these directories yourself once no other game needs them.
- Downloads are not locked. Do not run `setup`, `update` or `start` in
  parallel.

## Credits

License texts and third-party notices: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

- **[Einharr](https://github.com/Einharr)** – for the patched Proton runner
  (a [dwproton](https://github.com/dawn-winery/dwproton-mirror) build with the
  Wine ole32 patch) and for the trimmed package of the WebView2 runtime, from
  [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (MIT license). Both are redistributed here as release files; the runner is
  Einharr's build `SWG-Proton-1-test1`, renamed to
  `SWG-Proton-11.0-13-patched`.
- **Microsoft** – the WebView2 runtime itself (Fixed Version Runtime, Microsoft
  Edge WebView2) is Microsoft software (copyright Microsoft Corporation); its
  license notice is included as [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt).
  See also
  [developer.microsoft.com/microsoft-edge/webview2](https://developer.microsoft.com/en-us/microsoft-edge/webview2).
- **SWG Infinity** – [swginfinity.com](https://swginfinity.com)
- **SWGEmu** – for the emulator project and its community:
  [swgemu.com](https://www.swgemu.com)
- **Grumic** – for the community guide in the SWG Infinity Discord with the
  initial configuration (GE-Proton, disabled fsync, WebView2).
- Valve (Proton), GloriousEggroll, Lutris and the Wine project.

## Origin

This project was created with the help of GitHub Copilot. It is an unofficial
community project and is not affiliated with SWG Infinity.
