**English** | [Deutsch](TESTPLAN.de.md)

# Test plan: SWG Infinity launcher on Linux (Fedora, Ubuntu, Arch and openSUSE)

As of December 2026, v2.4.2. Successfully tested: Fedora 45 Workstation
(GNOME) and Fedora 45 KDE Plasma on real hardware, Ubuntu 26.04 LTS (GNOME),
Arch Linux (KDE Plasma) and openSUSE Tumbleweed (GNOME) in VMs. Installation,
launcher login, downloads and game start work on all four distribution
families. Bazzite (KDE Plasma) was tested in a VM up to the launcher UI. The
white launcher window is fixed; the cause was a Wine prefix that was not
created through UMU/Proton.

## Test environment

> **Local test configuration:** The addresses, the user name and the key file
> name in this table and in the defaults of `scripts/transfer-to-vms.sh`
> describe only the maintainer's local test VMs. They contain no credentials
> (no passwords or keys), are not part of the project configuration and are
> not needed to use SWG Infinity. For your own VMs set `SWG_VM_GNOME`,
> `SWG_VM_KDE`, `SWG_SSH_USER` and `SWG_SSH_KEY`.

| VM | Access | Desktop | Host |
| --- | --- | --- | --- |
| `swg-test-gnome` | `swgtest@192.168.122.63` | Fedora 45 Workstation, GNOME/Wayland | `.63` |
| `swg-test-kde` | `swgtest@192.168.122.118` | Fedora 45 KDE Plasma, Wayland | `.118` |
| `swg-test-ubuntu` | `swgtest@127.0.0.1` (port 2223) | Ubuntu 26.04 LTS, GNOME/Wayland | local (QEMU) |
| `swg-test-arch` | `swgtest@127.0.0.1` (port 2224) | Arch Linux, KDE Plasma/Wayland | local (QEMU) |
| `swg-test-suse` | `swgtest@127.0.0.1` (port 2228) | openSUSE Tumbleweed, GNOME/Wayland | local (QEMU) |

All VMs are reachable over SSH with `~/.ssh/swg-test_ed25519`. Before GUI
tests an unlocked graphical session for `swgtest` must be running.

Important notes:

- GUI tests in the Ubuntu VM need **at least 8 GB RAM** for the VM. With
  4 GB, `systemd-oomd` kills processes under load and the launcher stays a
  white window.
- When a GUI program is started over SSH, the session environment must be
  passed along, especially `DISPLAY`, `WAYLAND_DISPLAY` and `XAUTHORITY`
  (Xwayland's `-auth` argument, see `pgrep -af Xwayland`). Without
  `XAUTHORITY` Wine starts but opens no window ("Authorization required" in
  the log).

## Transfer

```bash
scripts/transfer-to-vms.sh --dry-run   # check only
scripts/transfer-to-vms.sh             # transfer the Git bundle and clone
```

The script transfers only committed files of the current branch as a Git
bundle over SSH/SCP and verifies the SHA-256 sum on the VM.
`config/local.env`, logs, caches, `.git` credentials and uncommitted files
are not transferred. Host requirements: clean working tree and a known SSH
host key in `~/.ssh/known_hosts`.

The script connects on port 22; the Ubuntu VM runs on port 2223. Transfer
the bundle manually there:

```bash
git bundle create /tmp/swg.bundle HEAD
scp -P 2223 /tmp/swg.bundle swgtest@127.0.0.1:~/
ssh -p 2223 swgtest@127.0.0.1 \
  "cd ~/swg-infinity-linux && git fetch ~/swg.bundle 'refs/heads/*:refs/remotes/transfer/*' && git checkout -B <branch> refs/remotes/transfer/<branch>"
```

## Project requirements

| Component | Requirement |
| --- | --- |
| Wine/Proton | Pinned `SWG-Proton-11.0-13-patched` (SHA-256 verified), 64-bit prefix, no system-wide Wine needed |
| Lutris | Package `lutris`; game registration in `pga.db` via `register-lutris.py` |
| Python | `python3`, PyYAML, Pillow (`python3-pillow` on Fedora, `python3-pil` on Debian/Ubuntu, `python-pillow` on Arch); the TLS helpers use only the standard library |
| TLS proxy | `openssl`, `curl`, `jq`, `7z`, `unzip`, `file`, `sha256sum`; local CA only in the Wine prefix; proxy only on `127.0.0.1:18080` and only while the launcher runs |
| 32-bit runtime | Fedora: `glibc.i686`, `gnutls.i686`, `mesa-libGL.i686`, Mesa/Vulkan packages (`i686`). Debian/Ubuntu: i386 multiarch (`dpkg --add-architecture i386`) with `libc6:i386`, `libgnutls30t64:i386`, `libgl1:i386`, `libglx-mesa0:i386`, `mesa-vulkan-drivers:i386`, `libvulkan1:i386`. Arch: multilib with `lib32-glibc`, `lib32-gnutls`, `lib32-mesa`, `lib32-vulkan-icd-loader` |
| System | Fedora 45, Ubuntu 26.04, Arch Linux or openSUSE Tumbleweed, x86_64, about 28–31 GB free (VM disk for both branches ≥ 80 GB), at least 4 GB RAM (8 GB for GUI tests in the VM) |

The full package list and order are in `bin/swg-infinity`
(`install_packages_fedora`, `install_packages_debian`, `setup`).

## Test cases per VM

### 1. Code transfer and integrity (without installation)

- `scripts/transfer-to-vms.sh --dry-run` on the host: SSH and bundle check OK.
- On the VM after the transfer: `git -C ~/swg-infinity-linux status`,
  `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD` match the host.
- No `config/local.env`, no SSH/Git keys, no logs in the target directory.
- `bash -n bin/swg-infinity install.sh scripts/lib/common.sh tests/run.sh scripts/transfer-to-vms.sh`
- `tests/run.sh` passes (needs `python3` with PyYAML, `bash`, `tar`, `grep`
  plus coreutils, findutils and diffutils).
- `python3 tests/check_docs.py` passes and `./bin/swg-infinity version` prints
  the version from `CHANGELOG.md`.

### 2. Prerequisites and setup

- `./bin/swg-infinity check` shows missing packages before the setup.
- `./bin/swg-infinity setup` installs packages/runner, creates the prefix,
  launcher, WebView2, game files and the Lutris entry.
- Fedora: `dnf`, RPM package names with `i686` suffixes.
  Debian/Ubuntu: `apt-get`, i386 multiarch is enabled when needed.
  Arch: `pacman`, multilib is enabled when needed.
  SUSE: `zypper`, the 32-bit libraries are in the main repositories.
- `./bin/swg-infinity doctor` reports 0 errors.
- The Lutris entry `swg-infinity` exists in `lutris --list-games --json`
  (needs a graphical session; otherwise `doctor` wrongly reports "not registered").
- Runner, WebView2 and prefix are under the expected paths in
  `~/.local/share` and `~/Games/swg-infinity`.

### 3. Start, launcher and display

- `./bin/swg-infinity start` starts the proxy and the launcher through Lutris.
- The launcher shows no white window; the WebView2 runtime is found and the
  login UI is usable.
- Manifest and game downloads work, no `CDN_UNAVAILABLE`.
- Pause and resume of a large download: the download continues at the
  already transferred position (`206` range response) instead of restarting.
- Switching to the Test Center branch: `manifest-tc.json` and `/files/tc/`
  are loaded without overwriting Live files.
- Closing the launcher window ends it without a crash
  (ole32 patch `RevokeDragDrop`).
- GNOME: start under Wayland, update dialog with `zenity` (if an update is
  available), HiDPI/scaling test with `./bin/swg-infinity scale 1.5`
  and reset with `scale reset`.
- KDE: start under Wayland/KWin, window and focus behaviour, the same
  proxy/download check; document differences from GNOME.

### 4. TLS proxy and security

- While the launcher runs, port 18080 listens only on `127.0.0.1`
  (`ss -ltnp 'sport = :18080'`), and not after the launcher ends.
- `curl --proxy http://127.0.0.1:18080 --cacert <ca.crt>` returns the
  manifest; a host that is not allowed is rejected.
- The CA certificate and private key exist only under
  `~/.local/state/swg-infinity-linux/tls` and in the Wine prefix, not in the
  Linux system CA store.
- No tokens, passwords or credentials in the repo, VM home, shell histories
  or logs.

### 5. Update, sync and cleanup

- `./bin/swg-infinity sync` checks the game files by MD5 and downloads only
  what is missing.
- `./bin/swg-infinity update` updates runner, launcher, WebView2 and the
  Lutris entry idempotently.
- `./bin/swg-infinity uninstall --yes` removes the installation cleanly
  without deleting the repo, `config/local.env` and system packages. The
  uninstall round runs on the Ubuntu VM (throwaway test object); on the
  Fedora VMs only after the GNOME/KDE comparison tests.

## Result protocol

Record per VM: distribution/desktop, date, commit, result of steps 1–5,
relevant log excerpts from Lutris/launcher and differences between GNOME and
KDE. Narrow down errors with `lutris -d`, `journalctl --user` and the
launcher logs; do not reset snapshots.

The detailed phase results (phases 3–11: VM creation, UMU prefix, launcher
fix, proxy, reviews) are kept by the maintainer outside the repository; the
repository only contains this test plan.
