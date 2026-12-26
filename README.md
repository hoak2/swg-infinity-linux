**English** | [Deutsch](README.de.md)

[![CI](https://github.com/hoak2/swg-infinity-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/hoak2/swg-infinity-linux/actions/workflows/ci.yml) [![Latest release](https://img.shields.io/github/v/release/hoak2/swg-infinity-linux)](https://github.com/hoak2/swg-infinity-linux/releases/latest) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

# SWG Infinity Launcher on Linux

Install and use the **SWG Infinity** launcher on Linux with Lutris, Proton and
a pinned WebView2 Fixed Version Runtime, to play on
[SWG Infinity](https://www.swginfinity.com/) – the largest and most active
Pre-Combat Upgrade (Pre-CU) Star Wars Galaxies emulator server, running on the
open-source SWGEmu platform. One command installs everything the Windows
launcher needs and registers the game in Lutris.

![SWG Infinity on Linux](docs/designer.webp)

## Contents

- [Features](#features)
- [Supported systems and requirements](#supported-systems-and-requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Launcher scaling](#launcher-scaling)
- [Updates and uninstallation](#updates-and-uninstallation)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Security and privacy](#security-and-privacy)
- [Support and feedback](#support-and-feedback)
- [Contributing](#contributing)
- [Development and testing](#development-and-testing)
- [License and third-party components](#license-and-third-party-components)

## Features

- One-command setup that installs Lutris, the runner, UMU, WebView2 and the
  game files, and registers the game in Lutris.
- Avoids the white launcher window by creating the Wine prefix through
  UMU/Proton; a plain Wine prefix can keep the window white. The setup also
  installs a pinned WebView2 runtime.
- Routes the launcher's manifest, update and game file requests through a
  local proxy.
- Optional Steam shortcut, adjustable launcher scaling and an installation
  check (`doctor`).
- Creates a desktop entry for the application menu and hides Wine's built-in
  helper entries with `hide-clutter`.
- Removable: `uninstall` removes the prefix, runner, WebView2 runtime, proxy
  certificates and the download cache.

## Supported systems and requirements

Successfully tested on x86_64 across all major Linux distribution families:

- **Debian/Ubuntu (`apt`)**: Ubuntu 26.04 LTS, Pop!_OS
- **Fedora/RHEL (`dnf`/`rpm-ostree`)**: Fedora 45 (GNOME and KDE Plasma), Nobara, Bazzite
- **Arch (`pacman`)**: Arch Linux, CachyOS, Manjaro
- **openSUSE/SUSE (`zypper`)**: openSUSE Tumbleweed

Other distributions based on these families may work as well.

- Immutable Fedora variants (Bazzite, Silverblue, Kinoite): missing packages
  are layered with `rpm-ostree`, which can require a reboot.
- The Steam Deck is not supported. For the Deck, use the independent project
  [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (Steam-based installer with its own patched Proton runner), which inspired
  parts of this project.
- Integrated GPUs are supported; a dedicated graphics card is not required.
  The setup installs the Mesa and Vulkan packages but does not check the GPU.
  With the proprietary NVIDIA driver, the 32-bit driver libraries are needed
  as well (for example `xorg-x11-drv-nvidia-libs.i686` from RPM Fusion).
- Administrator rights are required: the packages are installed through
  Polkit (`pkexec`).
- A graphical session is required: the game starts through Lutris.

Lutris itself is installed by the setup, and no system-wide Wine is needed.
Run all commands as a regular user, not as root.

<details>
<summary>Screenshots</summary>

| Distribution | Desktop | Screenshot |
| --- | --- | --- |
| Fedora 45 | GNOME | ![Launcher on Fedora 45 GNOME](docs/launcher-fedora-gnome.png) |
| Fedora 45 | KDE Plasma | ![Launcher on Fedora 45 KDE Plasma](docs/launcher-fedora-kde.png) |
| Ubuntu 26.04 LTS | GNOME | ![Launcher on Ubuntu 26.04 LTS GNOME](docs/launcher-ubuntu-gnome.png) |
| Arch Linux | KDE Plasma | ![Launcher on Arch Linux KDE Plasma](docs/launcher-arch-kde.png) |
| openSUSE Tumbleweed | GNOME | ![Launcher on openSUSE Tumbleweed GNOME](docs/launcher-suse-gnome.png?v=2) |
| CachyOS | KDE Plasma | ![Launcher on CachyOS KDE Plasma](docs/launcher-cachyos-kde.png) |
| Manjaro | KDE Plasma | ![Launcher on Manjaro KDE Plasma](docs/launcher-manjaro-kde.png) |
| Pop!_OS | COSMIC | ![Launcher on Pop!_OS COSMIC](docs/launcher-popos-cosmic.png) |
| Nobara | KDE Plasma | ![Launcher on Nobara KDE Plasma](docs/launcher-nobara-kde.png) |
| Bazzite | KDE Plasma | ![Launcher on Bazzite KDE Plasma](docs/launcher-bazzite-kde.png) |

</details>

## Installation

### Quick install

On a fresh system, one command is enough:

```bash
curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
```

It clones the repository to `~/swg-infinity-linux` (or updates an existing
clone) and starts the setup. A password prompt appears when the system
packages are installed. The script can be read in [install.sh](install.sh);
to use another directory, set `SWG_INSTALL_DIR`.

Then start the game:

```bash
cd ~/swg-infinity-linux && ./bin/swg-infinity start
```

Sign in to the launcher, select the **SWG Infinity** galaxy and choose your
character:

| Select the galaxy | Choose your character |
| --- | --- |
| ![Select the SWG Infinity galaxy](docs/game-galaxy-selection.png) | ![Choose your character](docs/game-character-selection.png) |

### Manual install

```bash
git clone https://github.com/hoak2/swg-infinity-linux.git
cd swg-infinity-linux
./bin/swg-infinity setup
```

### What the setup does

Except for the system packages, the setup installs everything in your home
directory:

1. Installs Lutris and the required packages, including 32-bit graphics,
   Vulkan, GnuTLS and glibc libraries.
2. Downloads the pinned runner `SWG-Proton-11.0-13-patched` and verifies its
   SHA-256 checksum.
3. Installs UMU if needed and verifies its SHA-256 checksum.
4. Creates a 64-bit Wine prefix at `~/Games/swg-infinity` through UMU and
   Proton. On first use, UMU downloads the Steam runtime (about 700 MB).
5. Downloads the Infinity Launcher.
6. Extracts the launcher and anti-cheat files into the prefix.
7. Downloads the pinned WebView2 Fixed Version Runtime, verifies its SHA-256
   checksum and makes it available to the launcher.
8. Downloads the SWG Live game files and verifies each file by MD5.
9. Registers the game in Lutris with the required settings.
10. Checks the installation.

The setup can be repeated; components that are already installed are
skipped.

| Component | Location |
| --- | --- |
| Wine prefix | `~/Games/swg-infinity` |
| Runner | `~/.local/share/lutris/runners/wine/SWG-Proton-11.0-13-patched` |
| UMU | `~/.local/share/lutris/runtime/umu/umu-run` |
| Steam runtime | `~/.local/share/umu` |
| WebView2 runtime | `~/.local/share/swg-infinity/webview2-fixed` |
| Download cache | `~/.cache/swg-infinity-linux` |
| State and TLS certificates | `~/.local/state/swg-infinity-linux` |

### The components

- **SWG-Proton** is a Proton 11.0-13 build (dwproton) with a Wine patch
  intended to stop the launcher from crashing when its window is closed.
- **WebView2** is Microsoft's browser component, which the launcher uses for
  its interface. The setup provides a pinned version of the WebView2 Fixed
  Version Runtime. What actually fixed the white launcher window was
  initializing a fresh Wine prefix through UMU/Proton; a prefix created by
  plain Wine can keep the window white, and switching the WebView2 version
  alone did not help. Existing prefixes are not migrated automatically.
- **UMU** is a runtime manager that runs Proton outside Steam. The setup uses
  it to create the Wine prefix together with the Steam runtime that Proton
  expects; Lutris also starts the launcher through UMU.

### Installing UMU manually

The setup installs UMU automatically if needed. To install UMU manually,
download the release, verify both SHA-256 checksums and install `umu-run`:

```bash
curl -fLO https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar
# archive sha256, expected: eb590691841f7fad3fc3ad8fd5db4ccb87849fe7948e62b28ece7a4ee48cc851
sha256sum umu-launcher-1.4.4-zipapp.tar
tar -xf umu-launcher-1.4.4-zipapp.tar
# launcher sha256, expected: d0005a58602041229cc467dab03dc0c0b9e8cce09a8145b16b7683244cf17804
sha256sum umu/umu-run
install -Dm755 umu/umu-run ~/.local/bin/umu-run
```

A `umu-run` in `~/.local/bin` is found automatically. Another location can be
set with `SWG_UMU_RUN`.

## Usage

Run the commands from the repository directory. The setup also creates the
symlink `~/.local/bin/swg-infinity` if no file exists there, so the commands
work from any directory as long as `~/.local/bin` is in your `PATH`.

| Command | Description |
| --- | --- |
| `./bin/swg-infinity setup` | Runs the full setup (first install or repair) |
| `./bin/swg-infinity start` | Starts the local proxy and the launcher through Lutris |
| `./bin/swg-infinity update` | Updates the runner, UMU, launcher, WebView2 runtime, game files and Lutris entry |
| `./bin/swg-infinity sync` | Checks the game files by MD5 and downloads missing or changed ones |
| `./bin/swg-infinity doctor` | Checks the installation and lists errors |
| `./bin/swg-infinity check` | Checks the prerequisites without changing anything |
| `./bin/swg-infinity scale` | Shows or changes the launcher scaling |
| `./bin/swg-infinity hide-clutter` | Hides Wine's built-in helper entries (WordPad, Minesweeper, ...) from the application menu |
| `./bin/swg-infinity version` | Shows the installed version |
| `./bin/swg-infinity self-update` | Updates this tool with `git pull` |
| `./bin/swg-infinity steam-add` | Adds the game to Steam as a non-Steam game |
| `./bin/swg-infinity uninstall` | Removes the installation |

Before the first setup, `check` also reports programs as missing that the
setup installs itself.

`make` provides these targets: `setup`, `update`, `start`, `sync`, `doctor`,
`check`, `version`, `hide-clutter` and `test`.

### Steam shortcut

`./bin/swg-infinity steam-add` adds SWG Infinity to Steam as a non-Steam game.
Steam only starts the `start` command; the game still runs through Lutris. If
Steam is running, the command asks to close it and restarts it afterwards. A
backup of `shortcuts.vdf` is created before every change, and running the
command again updates the entry. The repository must not be moved afterwards.
The command also sets an icon and artwork for the Steam library.

Flatpak Steam is not supported: it runs in a sandbox where host binaries such
as Lutris and this tool are unreachable.

### Lutris game profile

The game is registered in Lutris with the `wine` runner and the settings
below. `setup`, `update` and `start` write this profile again, so manual
changes to it are overwritten.

- The pinned runner is used as the Wine version.
- fsync is disabled (`fsync: false`, `PROTON_NO_FSYNC=1`, `WINEFSYNC=0`).
- `MouseWarpOverride` is set to `disable`.
- The launcher interface uses the pinned WebView2 runtime; no extra WebView2
  arguments are set. See
  [Launcher too small / scaling](TROUBLESHOOTING.md#launcher-too-small--scaling).
- HTTP and HTTPS requests are sent to the local proxy (`127.0.0.1:18080`).
- `WAYLAND_DISPLAY` is cleared, so Wine uses XWayland instead of its native
  Wayland driver.

### Configuration

Machine-specific settings go into `config/local.env`, which is not checked
into Git:

```bash
cp config/local.env.example config/local.env
```

| Variable | Purpose | Default |
| --- | --- | --- |
| `SWG_PREFIX` | Path of the Wine prefix | `~/Games/swg-infinity` |
| `SWG_WINE_VERSION` | Name of the runner directory | `SWG-Proton-11.0-13-patched` |
| `SWG_LUTRIS_RUNNER_DIR` | Directory that contains the runners | `~/.local/share/lutris/runners/wine` |
| `SWG_AUTO_UPDATE_CHECK` | `false` disables the update prompt at start | `true` |
| `SWG_LAUNCHER_SCALE` | Scaling of the launcher and the game | not set (1.0) |

All further defaults are listed in [config/default.env](config/default.env);
[config/local.env.example](config/local.env.example) shows the most common
overrides.

The file is read by the shell: use `${HOME}` instead of `~` and quote paths
that contain spaces.

## Launcher scaling

On high-DPI displays the launcher can be too small. `scale` sets its size
permanently. No value is set by default, which corresponds to 1.0:

```bash
./bin/swg-infinity scale          # show the current value
./bin/swg-infinity scale 1.5      # for example 1.25, 1.5 or 2.0
./bin/swg-infinity scale reset    # back to 1.0
```

The value applies to the whole Wine prefix, so it enlarges the launcher and
the game together. Scaling the launcher alone is not available. To keep the
game small, reset the value and change the resolution and the interface size
in the game options instead. Details and the launcher settings for the size of
the game are in the
[troubleshooting guide](TROUBLESHOOTING.md#launcher-too-small--scaling).

![Launcher: Settings, Quality of Life, Display & Scaling](docs/launcher-display-settings.png)

## Updates and uninstallation

### Update prompt at start

![Update dialog when starting via Steam](docs/update-dialog.png)

Before the game starts, `start` checks for up to eight seconds whether the
repository has new commits and asks whether to update. Without network access,
with local changes in the repository or without a way to show a dialog, the
game starts without asking. The prompt can be turned off with
`SWG_AUTO_UPDATE_CHECK=false` in `config/local.env`.

After an update, run `./bin/swg-infinity update` if the runner or launcher
version has changed.

### Updating the game components

`./bin/swg-infinity update` performs these steps:

1. Checks the patched `SWG-Proton-11.0-13-patched` runner; an existing
   installation is kept as it is.
2. Checks UMU and installs it if it is missing or not working.
3. Checks the Wine prefix; an incomplete prefix is initialized through UMU.
4. Downloads the current Infinity Launcher; a new file only replaces the
   existing launcher installation.
5. Checks the pinned WebView2 runtime and updates it when the version changes.
6. Downloads the current SWG manifest with Linux `curl`.
7. Checks all game files by MD5 and only re-downloads new or changed files.
8. Updates the Lutris configuration.

The launcher can also download game updates itself through the local proxy. If
that fails, `./bin/swg-infinity sync` downloads the game files directly.

### Uninstall

```bash
./bin/swg-infinity uninstall                # asks first
./bin/swg-infinity uninstall --yes          # without confirmation
./bin/swg-infinity uninstall --keep-prefix  # keep the prefix incl. game files
./bin/swg-infinity uninstall --keep-cache   # keep the download cache
```

`uninstall` removes the Lutris entry, the Steam shortcut, the runner, the
WebView2 runtime, the local TLS certificates, the `~/.local/bin/swg-infinity`
symlink created by the setup, the Wine prefix with the game files and the
download cache. It does not remove everything: the repository,
`config/local.env`, the system packages, UMU and the Steam runtime in
`~/.local/share/umu` remain (see [Known limitations](#known-limitations)).

## Troubleshooting

Run a check first:

```bash
./bin/swg-infinity doctor
```

For detailed Lutris logs, start Lutris with `lutris -d`. The logs of the
launcher and of Lutris are stored in their respective program data folders.

| Problem | Solution |
| --- | --- |
| The launcher window stays white | See [White launcher window](TROUBLESHOOTING.md#white-launcher-window) |
| The launcher reports `CDN_UNAVAILABLE` or interrupted downloads | Start the game with `./bin/swg-infinity start` so that the launcher uses the local proxy, or run `./bin/swg-infinity sync`. See [Launcher reports CDN errors](TROUBLESHOOTING.md#launcher-reports-cdn-errors-when-downloading-the-game) |
| The UMU installation fails | See [UMU installation fails](TROUBLESHOOTING.md#umu-installation-fails) |
| The launcher or the game has the wrong size | See [Launcher scaling](#launcher-scaling) and [Game too small or too large](TROUBLESHOOTING.md#game-too-small-or-too-large-zoom-in-game) |
| The mouse pointer is offset or wrong in the launcher (for example a double arrow) | Check the desktop scaling first; see [Mouse pointer offset in the launcher](TROUBLESHOOTING.md#mouse-pointer-offset-in-the-launcher). The Lutris profile already disables mouse warping. |
| Network Test shows `Request timed out` for Game Login Server | False alarm when the server does not answer ICMP ping; see [Network Test: Game Login Server reports Request timed out](TROUBLESHOOTING.md#network-test-game-login-server-reports-request-timed-out) |

## Known limitations

- Complete existing Wine prefixes are left as they are; there is no automatic
  migration. An incomplete prefix can be initialized again through UMU and
  may change in the process, although existing data is not deleted. To get the
  current configuration for the launcher, set up a new prefix as described in
  [White launcher window](TROUBLESHOOTING.md#white-launcher-window).
- An incomplete Proton runner is not repaired automatically. If `proton` is
  missing, `setup` stops with an error instead of replacing the runner.
- `uninstall` keeps the UMU launcher under the Lutris runtime directory,
  because Lutris may share it with other games. The Steam runtime in
  `~/.local/share/umu` (about 700 MB with the pinned runner, more if other
  Proton versions are used) and UMU's cache in `~/.cache/umu` remain as well.
  Delete these directories yourself once no other game needs them.
- Downloads are not locked. Do not run `setup`, `update` or `start` in
  parallel.

## Security and privacy

**Local proxy.** `start` runs a proxy on `127.0.0.1:18080`. It is only
reachable from this computer and stops when the launcher closes. It accepts
connections only to `updater.swginfinity.com`, `api2.swginfinity.com` and
`repo.steampowered.com` and rejects everything else. Game file URLs from the
manifest must use HTTPS and one of these hosts or `cdn.swginfinity.com`. The
launcher is configured to use this proxy for its manifest, update and game
file requests.

**Local certificate.** The proxy uses a certificate authority that is created
on your machine. It is trusted only inside the game's Wine prefix, not in the
system or in your browser. The keys are stored with restricted permissions in
`~/.local/state/swg-infinity-linux/tls` and are removed by `uninstall`.

**Downloads.** The runner, UMU and the WebView2 runtime are checked against
pinned SHA-256 checksums before they are installed. Game files are checked
against the MD5 sums in the SWG manifest. The launcher itself is downloaded
over HTTPS from the SWG Infinity update server.

**Network access.** The scripts connect to the internet only to download
these components, the game files and the Steam runtime, to fetch the Steam
icon (only with `steam-add`) and to check this repository for updates. They do
not collect or send usage data.

**Changes to the system.** Besides the files in your home directory, the setup
installs the system packages with `dnf` (Fedora), `apt` (Debian/Ubuntu),
`pacman` (Arch) or `zypper` (openSUSE/SUSE), adds the 32-bit i386 architecture
on Debian/Ubuntu (`dpkg --add-architecture i386`), enables the `multilib`
repository in `/etc/pacman.conf` on Arch if needed, and adds an entry to the
Lutris database. Only `steam-add` and `uninstall` change Steam's
`shortcuts.vdf`, and a backup is created before every change.

See [SECURITY.md](SECURITY.md) for how downloads are verified, where data and
keys are stored, and how to report a vulnerability.

## Support and feedback

Bug reports and questions are welcome in the
[GitHub issues](https://github.com/hoak2/swg-infinity-linux/issues). Please do
not open a public issue for a suspected security vulnerability; report it
privately as described in [SECURITY.md](SECURITY.md#reporting-a-security-issue).

When reporting a problem, include the output of `./bin/swg-infinity version`
and `./bin/swg-infinity doctor`, your distribution and desktop, and the
relevant log lines.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, coding
conventions and release checklist. In short: develop on a `feature/*` branch
from `develop`, keep the English and German documentation in sync, add a
changelog entry under `## Unreleased` and make sure the tests pass.

## Development and testing

- [CHANGELOG.md](CHANGELOG.md) lists all changes per release.
- [docs/TESTPLAN.md](docs/TESTPLAN.md) describes the test plan and the test
  VMs.
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) covers known problems and fixes.

Run the local checks from the repository directory:

```bash
bash tests/run.sh
python3 tests/proxy_loopback.py
python3 tests/check_docs.py
```

## License and third-party components

Release assets (runner, WebView2 package) are passed on as-is, without
warranty; sources, licenses and build references are listed in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

### License

The scripts in this repository are licensed under the
[MIT License](LICENSE).

### Third-party components

The setup downloads or redistributes the following components, which keep
their own licenses. The license texts and notices are in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

| Component | License | Source |
| --- | --- | --- |
| Runner `SWG-Proton-11.0-13-patched` | MIT (build by Einharr); contains Proton, Wine, DXVK and vkd3d-proton under their licenses | Redistributed with release `v1.0.1` |
| WebView2 Fixed Version Runtime | Microsoft license, see [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt) | Redistributed with release `v1.0.1` |
| UMU (umu-launcher) | GPLv3 | Downloaded from the official GitHub release |
| Steam Linux Runtime | Valve | Downloaded by UMU |
| Infinity Launcher and game files | SWG Infinity | Downloaded from the official servers |

### Acknowledgements

- **[Einharr](https://github.com/Einharr)** – for the patched Proton runner
  and the trimmed WebView2 package from
  [Einharr/SWG-infinity-proton](https://github.com/Einharr/SWG-infinity-proton)
  (MIT license). The runner is Einharr's build `SWG-Proton-1-test1`, renamed
  to `SWG-Proton-11.0-13-patched`.
- **Microsoft** – for the WebView2 runtime (Fixed Version Runtime, Microsoft
  Edge WebView2). The license notice is in
  [WEBVIEW2-LICENSE.txt](WEBVIEW2-LICENSE.txt); see also the
  [WebView2 documentation](https://developer.microsoft.com/en-us/microsoft-edge/webview2).
- **SWG Infinity** – [swginfinity.com](https://swginfinity.com)
- **SWGEmu** – for the emulator project and its community:
  [swgemu.com](https://www.swgemu.com)
- **Grumic** – for the community guide in the SWG Infinity Discord with the
  historical initial configuration (GE-Proton, disabled fsync, WebView2).
  GE-Proton is not required by this setup.
- Valve (Proton), GloriousEggroll, the
  [umu-launcher](https://github.com/Open-Wine-Components/umu-launcher)
  project, Lutris and the Wine project.

### About this project

This is an unofficial community project that installs and runs the SWG
Infinity launcher on Linux. It is not affiliated with SWG Infinity or SWGEmu.
Created with the help of GitHub Copilot.
