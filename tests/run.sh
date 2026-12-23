#!/usr/bin/env bash

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

for script in bin/swg-infinity install.sh scripts/lib/common.sh tests/run.sh scripts/transfer-to-vms.sh; do
  bash -n "${script}"
done

test_home="$(mktemp -d)"
trap 'rm -rf -- "${test_home}"' EXIT
mkdir -p "${test_home}/tmp"

# Run a test in a clean environment. Only PATH comes from the caller: HOME and
# the XDG directories lie in the test directory, WINEPREFIX and all SWG_*
# variables are unset. No test can modify a real Wine prefix, runner, UMU
# installation or XDG directory.
sandbox() {
  env -i \
    PATH="${PATH:-/usr/bin:/bin}" \
    HOME="${test_home}" \
    TMPDIR="${test_home}/tmp" \
    XDG_DATA_HOME="${test_home}/.local/share" \
    XDG_CACHE_HOME="${test_home}/.cache" \
    XDG_STATE_HOME="${test_home}/.local/state" \
    XDG_CONFIG_HOME="${test_home}/.config" \
    SWG_DISABLE_LOCAL_ENV=1 \
    "$@"
}

# Stop a test before it writes anything if a project path leads outside the
# test directory, for example through config/local.env.
cat > "${test_home}/assert-isolated.sh" <<'EOF'
for variable in SWG_PREFIX SWG_RUNNER_DIR SWG_WINE_BIN SWG_WINESERVER_BIN SWG_UMU_RUN SWG_UMU_CACHE SWG_CACHE_DIR SWG_STATE_DIR; do
  if [[ "${!variable}" != "${HOME}/"* ]]; then
    echo "Test isolation violated: ${variable}=${!variable}" >&2
    exit 1
  fi
done
EOF

sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  install_user_command
  install_user_command
'
(cd "${test_home}" && sandbox ./.local/bin/swg-infinity help >/dev/null)
rm "${test_home}/.local/bin/swg-infinity"
printf 'existing\n' > "${test_home}/.local/bin/swg-infinity"
sandbox bash -c 'source bin/swg-infinity help >/dev/null; install_user_command'
grep -Fxq existing "${test_home}/.local/bin/swg-infinity"

# Starting without a complete Wine prefix must stop with a clear message
# before prepare-tls-proxy.py touches the prefix.
if sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  check_for_update() { :; }
  require_command() { :; }
  prefix_is_initialized() { return 1; }
  start
' > /dev/null 2> "${test_home}/start-prefix.err"; then
  echo "start accepted a missing Wine prefix." >&2
  exit 1
fi
grep -Fq "Wine prefix is missing or incomplete" "${test_home}/start-prefix.err"

# Exercise the real package selection without running dnf or requiring Fedora.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  detect_distro() { echo fedora; }
  check_distro() { :; }
  is_ostree() { return 1; }
  require_command() { :; }
  run_as_root() {
    [[ "$1" == dnf && "$2" == -y && "$3" == install ]] || return 1
    shift 3
    for package in glibc.i686 gnutls.i686 mesa-libGL.i686 mesa-dri-drivers.i686 mesa-vulkan-drivers.i686 vulkan-loader.i686; do
      printf "%s\n" "$@" | grep -Fxq "$package" || return 1
    done
  }
  install_packages
'

# Immutable Fedora: missing packages are layered with rpm-ostree, then setup
# stops and asks for a reboot.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  detect_distro() { echo fedora; }
  check_distro() { :; }
  is_ostree() { return 0; }
  require_command() { :; }
  rpm() { case "${2:-}" in lutris|curl) return 0 ;; esac; return 1; }
  run_as_root() { printf "%s\n" "$@" > "${HOME}/layered"; }
  ( install_packages )
  grep -Fxq -- "--idempotent" "${HOME}/layered"
  grep -Fxq "glibc.i686" "${HOME}/layered"
  grep -Fxq "wine-core" "${HOME}/layered"
  ! grep -Fxq "lutris" "${HOME}/layered"
'

# Immutable Fedora with every package present: no layering, no reboot.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  detect_distro() { echo fedora; }
  check_distro() { :; }
  is_ostree() { return 0; }
  require_command() { :; }
  rpm() { return 0; }
  run_as_root() { : > "${HOME}/layered-atomic-all-present"; }
  ( install_packages )
  [[ ! -e "${HOME}/layered-atomic-all-present" ]]
'

# Same for the Arch package selection (multilib + pacman).
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  detect_distro() { echo arch; }
  check_distro() { :; }
  require_command() { :; }
  printf "[options]\n#[multilib]\n#Include = /etc/pacman.d/mirrorlist\n" > "${HOME}/pacman.conf"
  export SWG_PACMAN_CONF="${HOME}/pacman.conf"
  run_as_root() {
    case "$1" in
      sed) return 0 ;;
      pacman)
        shift
        case " $* " in
          *" -Sy "*) ;;
          *" -S "*)
            for package in lib32-glibc lib32-gnutls lib32-mesa lib32-vulkan-icd-loader; do
              printf "%s\n" "$@" | grep -Fxq "$package" || return 1
            done ;;
          *) return 1 ;;
        esac ;;
      *) return 1 ;;
    esac
  }
  install_packages
'

# Same for the Debian/Ubuntu package selection (multiarch + apt).
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  detect_distro() { echo debian; }
  check_distro() { :; }
  require_command() { :; }
  dpkg() { printf "amd64\n"; }
  run_as_root() {
    if [[ "$1" == env ]]; then shift 2; fi
    case "$1" in
      dpkg) [[ "$2" == --add-architecture && "$3" == i386 ]] ;;
      apt-get)
        shift
        case " $* " in
          *" update "*) ;;
          *" install "*)
            for package in libc6:i386 libgnutls30t64:i386 libgl1:i386 libglx-mesa0:i386 mesa-vulkan-drivers:i386 libvulkan1:i386; do
              printf "%s\n" "$@" | grep -Fxq "$package" || return 1
            done ;;
          *) return 1 ;;
        esac ;;
      *) return 1 ;;
    esac
  }
  install_packages
'

# Prefix creation requires UMU and never falls back to plain Wine.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  . "${HOME}/assert-isolated.sh"
  export PATH="/usr/bin:/bin"
  export SWG_PREFIX="${HOME}/prefix"
  mkdir -p "${SWG_PREFIX}" "${SWG_RUNNER_DIR}/files/bin" "${SWG_XDG_DATA_HOME}/lutris/runtime/umu"
  : > "${SWG_RUNNER_DIR}/proton"; chmod +x "${SWG_RUNNER_DIR}/proton"

  cat > "${SWG_WINE_BIN}" <<EOF
#!/bin/bash
: > "${HOME}/wine-calls"
EOF
  printf "#!/bin/bash\nexit 0\n" > "${SWG_WINESERVER_BIN}"
  chmod +x "${SWG_WINE_BIN}" "${SWG_WINESERVER_BIN}"

  cat > "${SWG_UMU_RUN}" <<EOF
#!/bin/bash
if [ -f "\${WINEPREFIX}/system.reg" ]; then
  printf "pre:%s\n" "\$(cat "\${WINEPREFIX}/system.reg")" >> "${HOME}/umu-calls"
fi
printf "%s|%s|%s\n" "\${PROTONPATH}" "\${WINEPREFIX}" "\${GAMEID}" >> "${HOME}/umu-calls"
[[ "\${UMU_FAIL:-0}" == 1 ]] && exit 1
mkdir -p "\${WINEPREFIX}"
: > "\${WINEPREFIX}/system.reg"
: > "\${WINEPREFIX}/user.reg"
: > "\${WINEPREFIX}/userdef.reg"
EOF
  chmod +x "${SWG_UMU_RUN}"

  # UMU available: correct runner, prefix and game id are passed.
  initialize_prefix
  grep -Fxq "${SWG_RUNNER_DIR}|${SWG_PREFIX}|umu-default" "${HOME}/umu-calls"

  # Repeated run with an existing prefix is a no-op (no migration).
  rm -f "${HOME}/umu-calls"
  initialize_prefix
  [[ ! -e "${HOME}/umu-calls" ]]

  # Partial prefix: retried via UMU, existing registry data is not deleted first.
  rm -f "${HOME}/umu-calls"
  printf "keep\n" > "${SWG_PREFIX}/system.reg"
  rm -f "${SWG_PREFIX}/user.reg" "${SWG_PREFIX}/userdef.reg"
  initialize_prefix 2>"${HOME}/partial-stderr"
  grep -q "Incomplete Wine prefix" "${HOME}/partial-stderr"
  grep -Fxq "pre:keep" "${HOME}/umu-calls"

  # UMU initialization failure: non-zero, clear error, no Wine fallback.
  rm -rf "${SWG_PREFIX}"; mkdir -p "${SWG_PREFIX}"
  rm -f "${HOME}/umu-calls" "${HOME}/wine-calls"
  export UMU_FAIL=1
  if ( initialize_prefix ) 2>"${HOME}/fail-stderr"; then
    echo "initialize_prefix unexpectedly succeeded" >&2; exit 1
  fi
  unset UMU_FAIL
  grep -q "UMU could not create the Wine prefix" "${HOME}/fail-stderr"
  [[ ! -e "${HOME}/wine-calls" ]]

  # UMU missing: hard error, no silent Wine initialization.
  # Skip when the host provides a system-wide umu-run: then UMU is not
  # missing and the error path cannot be reached (finding N10).
  mv "${SWG_UMU_RUN}" "${SWG_UMU_RUN}.off"
  rm -rf "${SWG_PREFIX}"; mkdir -p "${SWG_PREFIX}"
  if find_umu_run >/dev/null 2>&1; then
    echo "skip: a system-wide UMU is present" >&2
    mv "${SWG_UMU_RUN}.off" "${SWG_UMU_RUN}"
  else
    if ( initialize_prefix ) 2>"${HOME}/missing-stderr"; then
      echo "initialize_prefix unexpectedly succeeded without UMU" >&2; exit 1
    fi
    grep -q "UMU runtime not found" "${HOME}/missing-stderr"
    [[ ! -e "${HOME}/wine-calls" ]]
    mv "${SWG_UMU_RUN}.off" "${SWG_UMU_RUN}"
  fi

  # Remove the stubs: the following tests must start without any UMU or runner.
  rm -f -- "${SWG_UMU_RUN}.off" "${SWG_UMU_RUN}" "${SWG_WINE_BIN}" "${SWG_WINESERVER_BIN}" "${SWG_RUNNER_DIR}/proton"
  [[ ! -e "${SWG_UMU_RUN}" && ! -e "${SWG_WINE_BIN}" && ! -e "${SWG_RUNNER_DIR}/proton" ]]
'

# UMU installation: verified download, existing install kept, bad checksum fails.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  . "${HOME}/assert-isolated.sh"
  export PATH="/usr/bin:/bin"
  export SWG_UMU_RUN="${HOME}/umu/bin/umu-run"
  # Ignore a system-wide UMU so the install path is exercised on every host.
  find_umu_run() { if [[ -x "${SWG_UMU_RUN}" ]]; then printf "%s\n" "${SWG_UMU_RUN}"; fi; }
  mkdir -p "${HOME}/fixture/umu"
  cat > "${HOME}/fixture/umu/umu-run" <<EOF
#!/bin/bash
echo "umu-launcher version 1.4.4"
EOF
  chmod +x "${HOME}/fixture/umu/umu-run"
  tar -cf "${HOME}/umu.tar" -C "${HOME}/fixture" umu
  export SWG_UMU_URL="file://${HOME}/umu.tar"
  export SWG_UMU_ARCHIVE_SHA256="$(sha256sum "${HOME}/umu.tar" | cut -d" " -f1)"
  export SWG_UMU_RUN_SHA256="$(sha256sum "${HOME}/fixture/umu/umu-run" | cut -d" " -f1)"
  download_file() { mkdir -p "$(dirname "$2")"; cp "${1#file://}" "$2"; }

  # No UMU exists at this point: nothing is reported as broken or replaced.
  install_umu 2>"${HOME}/install-stderr"
  ! grep -q "is not working" "${HOME}/install-stderr"
  [ -x "${SWG_UMU_RUN}" ]
  "${SWG_UMU_RUN}" --version | grep -q "1.4.4"

  # An existing working UMU is not replaced or downloaded again.
  cp "${SWG_UMU_RUN}" "${HOME}/good-umu"
  export SWG_UMU_URL="file://${HOME}/missing.tar"
  install_umu
  cmp "${SWG_UMU_RUN}" "${HOME}/good-umu"

  # A checksum mismatch aborts and does not install anything.
  rm -f "${SWG_UMU_RUN}" "${SWG_UMU_CACHE}"
  export SWG_UMU_URL="file://${HOME}/umu.tar"
  export SWG_UMU_ARCHIVE_SHA256="0000000000000000000000000000000000000000000000000000000000000000"
  if ( install_umu ) 2>"${HOME}/umu-stderr"; then
    echo "install_umu unexpectedly succeeded" >&2; exit 1
  fi
  grep -q "checksum mismatch" "${HOME}/umu-stderr"
  [[ ! -e "${SWG_UMU_RUN}" ]]
'

# An incomplete runner (wine present, proton missing) is never replaced or deleted.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  . "${HOME}/assert-isolated.sh"
  export PATH="/usr/bin:/bin"
  mkdir -p "${SWG_RUNNER_DIR}/files/bin"
  for file in wine wineserver; do
    : > "${SWG_RUNNER_DIR}/files/bin/${file}"; chmod +x "${SWG_RUNNER_DIR}/files/bin/${file}"
  done
  rm -f "${SWG_RUNNER_DIR}/proton"
  printf "keep\n" > "${SWG_RUNNER_DIR}/marker"
  export SWG_PROTON_URL="file://${HOME}/missing.tar.xz"

  if ( install_proton ) 2>"${HOME}/proton-stderr"; then
    echo "install_proton unexpectedly succeeded without proton" >&2; exit 1
  fi
  grep -q "is incomplete" "${HOME}/proton-stderr"
  grep -q "Safe fix" "${HOME}/proton-stderr"
  grep -Fxq "keep" "${SWG_RUNNER_DIR}/marker"
  [[ -x "${SWG_WINE_BIN}" && -x "${SWG_WINESERVER_BIN}" ]]

  # Remove the stubs: nothing may survive this block.
  rm -f -- "${SWG_WINE_BIN}" "${SWG_WINESERVER_BIN}" "${SWG_RUNNER_DIR}/proton" "${SWG_RUNNER_DIR}/marker"
  [[ ! -e "${SWG_RUNNER_DIR}/proton" && ! -e "${SWG_RUNNER_DIR}/marker" ]]
'

# Downloads resume by default, but a stale .part file must not block them.
sandbox bash -c '
  set -Eeuo pipefail
  source scripts/lib/common.sh
  mkdir -p "$HOME/downloads"
  printf "hello world\n" > "$HOME/downloads/source"
  printf "hello " > "$HOME/downloads/partial.part"
  download_file "file://$HOME/downloads/source" "$HOME/downloads/partial"
  cmp "$HOME/downloads/source" "$HOME/downloads/partial"
  printf "stale-and-longer-than-source\n" > "$HOME/downloads/stale.part"
  download_file "file://$HOME/downloads/source" "$HOME/downloads/stale"
  cmp "$HOME/downloads/source" "$HOME/downloads/stale"
  printf "stale\n" > "$HOME/downloads/dynamic.part"
  download_file "file://$HOME/downloads/source" "$HOME/downloads/dynamic" no
  cmp "$HOME/downloads/source" "$HOME/downloads/dynamic"
'

# The Lutris runtime helper downloads nothing when all components exist.
sandbox python3 - <<'PY'
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as temporary:
    runtime = Path(temporary) / "runtime"
    for name in ("dxvk", "vkd3d", "dxvk-nvapi", "d3d_extras"):
        for arch in ("x64", "x32"):
            (runtime / name / "v1" / arch).mkdir(parents=True)
    result = subprocess.run(
        ["python3", "scripts/lutris-runtime.py", "--runtime-dir", str(runtime)],
        capture_output=True, text=True, check=True,
    )
    assert result.stdout.count("already present") == 4, result.stdout
PY

# Lutris reads game configs from ~/.config/lutris when it exists, else from
# the XDG data directory.
sandbox bash -c '
  set -Eeuo pipefail
  source bin/swg-infinity help >/dev/null
  [[ "$(lutris_config_games_dir)" == "${SWG_XDG_DATA_HOME}/lutris/games" ]]
  mkdir -p "${SWG_XDG_CONFIG_HOME}/lutris"
  [[ "$(lutris_config_games_dir)" == "${SWG_XDG_CONFIG_HOME}/lutris/games" ]]
'

sandbox python3 - <<'PY'
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import yaml

compile(Path("scripts/register-lutris.py").read_text(encoding="utf-8"), "register-lutris.py", "exec")
compile(Path("scripts/sync-game.py").read_text(encoding="utf-8"), "sync-game.py", "exec")
compile(Path("scripts/prepare-tls-proxy.py").read_text(encoding="utf-8"), "prepare-tls-proxy.py", "exec")
compile(Path("scripts/tls-proxy.py").read_text(encoding="utf-8"), "tls-proxy.py", "exec")
compile(Path("scripts/steam-add.py").read_text(encoding="utf-8"), "steam-add.py", "exec")
compile(Path("scripts/desktop-add.py").read_text(encoding="utf-8"), "desktop-add.py", "exec")
compile(Path("scripts/set-dpi.py").read_text(encoding="utf-8"), "set-dpi.py", "exec")
compile(Path("scripts/unregister-lutris.py").read_text(encoding="utf-8"), "unregister-lutris.py", "exec")

with tempfile.TemporaryDirectory() as temporary:
    temporary_path = Path(temporary)
    database = temporary_path / "pga.db"
    connection = sqlite3.connect(database)
    connection.execute(
        """
        CREATE TABLE games (
            id INTEGER PRIMARY KEY,
            name TEXT,
            sortname TEXT,
            slug TEXT,
            installer_slug TEXT,
            platform TEXT,
            runner TEXT,
            executable TEXT,
            directory TEXT,
            updated DATETIME,
            installed INTEGER,
            installed_at INTEGER,
            configpath TEXT
        )
        """
    )
    connection.commit()
    connection.close()

    prefix = temporary_path / "prefix"
    subprocess.run(
        [
            "python3",
            "scripts/register-lutris.py",
            str(database),
            "lutris/swg-infinity.yml",
            str(temporary_path / "games"),
            "swg-infinity",
            str(prefix),
            str(temporary_path / "webview2"),
            str(temporary_path / "runner with spaces" / "files/bin/wine"),
        ],
        check=True,
    )

    config_path = sqlite3.connect(database).execute(
        "SELECT configpath FROM games WHERE slug = 'swg-infinity'"
    ).fetchone()[0]
    config = yaml.safe_load(
        (temporary_path / "games" / f"{config_path}.yml").read_text(encoding="utf-8")
    )
    assert config["game"]["prefix"] == str(prefix)
    assert config["game"]["exe"] == str(prefix / "drive_c/SWGInfinity/infinity-launcher.exe")
    assert config["wine"]["version"] == "custom"
    assert config["wine"]["custom_wine_path"] == str(temporary_path / "runner with spaces" / "files/bin/wine")
    assert config["system"]["env"]["WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"] == (
        "Z:" + str(temporary_path / "webview2").replace("/", "\\")
    )
    config_file = temporary_path / "games" / f"{config_path}.yml"
    config_file.write_text("wine:\n  version: old-runner\n", encoding="utf-8")
    subprocess.run(
        [
            "python3", "scripts/register-lutris.py", str(database),
            "lutris/swg-infinity.yml", str(temporary_path / "games"), "swg-infinity",
            str(prefix), str(temporary_path / "webview2"),
            str(temporary_path / "runner with spaces" / "files/bin/wine"),
        ],
        check=True,
    )
    assert yaml.safe_load(config_file.read_text(encoding="utf-8"))["wine"] == config["wine"]

    # YAML special characters in paths must not break the generated config.
    special_prefix = temporary_path / "prefix: with # specials"
    subprocess.run(
        [
            "python3", "scripts/register-lutris.py", str(database),
            "lutris/swg-infinity.yml", str(temporary_path / "games"), "swg-infinity",
            str(special_prefix), str(temporary_path / "webview2"),
            str(temporary_path / "runner with spaces" / "files/bin/wine"),
        ],
        check=True,
    )
    special_config = yaml.safe_load(config_file.read_text(encoding="utf-8"))
    assert special_config["game"]["prefix"] == str(special_prefix)
    assert special_config["game"]["exe"] == str(special_prefix / "drive_c/SWGInfinity/infinity-launcher.exe")
    assert special_config["game"]["working_dir"] == str(special_prefix / "drive_c/SWGInfinity")

    dpi_prefix = temporary_path / "dpi"
    dpi_prefix.mkdir()
    (dpi_prefix / "user.reg").write_text(
        '[Software\\\\Wine\\\\Fonts] 1\n"Codepages"="1252,850"\n"LogPixels"=dword:00000060\n\n[Other] 1\n"A"="b"\n',
        encoding="utf-8",
    )
    subprocess.run(["python3", "scripts/set-dpi.py", str(dpi_prefix), "2.0"], check=True)
    dpi_text = (dpi_prefix / "user.reg").read_text(encoding="utf-8")
    assert '"LogPixels"=dword:000000c0' in dpi_text and '"A"="b"' in dpi_text

    proxy_prefix = temporary_path / "proxy-prefix"
    proxy_prefix.mkdir()
    (proxy_prefix / "user.reg").write_text('#arch=win64\n\n[Software\\\\Foo] 1\n"a"="b"\n', encoding="utf-8")
    os.chmod(proxy_prefix / "user.reg", 0o640)
    (proxy_prefix / "system.reg").write_bytes(b"#arch=win64\n\xff\n")
    os.chmod(proxy_prefix / "system.reg", 0o644)
    for _ in range(2):
        subprocess.run(
            ["python3", "scripts/prepare-tls-proxy.py", str(temporary_path / "tls"), str(proxy_prefix)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    proxy_text = (proxy_prefix / "user.reg").read_text(encoding="utf-8")
    assert proxy_text.count("Internet Settings]") == 1 and '"a"="b"' in proxy_text
    # Atomic writes preserve the original registry bytes and permissions.
    assert b"\xff\n" in (proxy_prefix / "system.reg").read_bytes()
    assert (proxy_prefix / "user.reg").stat().st_mode & 0o777 == 0o640
    assert (proxy_prefix / "system.reg").stat().st_mode & 0o777 == 0o644
    assert not list(proxy_prefix.glob(".*.reg.*")), "temporary registry file left behind"
    # umask 0o077 protects the state directory and private keys from the start.
    assert (temporary_path / "tls").stat().st_mode & 0o777 == 0o700
    for name in ("ca.key", "server.key"):
        assert (temporary_path / "tls" / name).stat().st_mode & 0o777 == 0o600
PY

sandbox python3 - "${ROOT}" <<'PY'
import pathlib
import sys

import yaml

root = pathlib.Path(sys.argv[1])
config = yaml.safe_load((root / "lutris/swg-infinity.yml").read_text(encoding="utf-8"))

assert config["runner"] == "wine"
assert config["game"]["prefix"] == "$SWG_PREFIX"
assert config["game"]["exe"] == "$SWG_LAUNCHER_EXE"
assert config["game"]["working_dir"] == "$SWG_GAME_DIR"
assert config["wine"]["version"] == "custom"
assert config["wine"]["custom_wine_path"] == "$SWG_WINE_BIN"
assert config["wine"]["fsync"] is False
assert config["system"]["gamemode"] is False
assert config["wine"]["MouseWarpOverride"] == "disable"
assert config["system"]["env"]["PROTON_NO_FSYNC"] == "1"
assert config["system"]["env"]["WINEFSYNC"] == "0"
assert config["system"]["env"]["HTTPS_PROXY"] == "http://127.0.0.1:18080"
assert config["system"]["env"]["WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"] == "$SWG_WEBVIEW2_DIR"
PY

sandbox python3 - <<'PY'
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    target = root / "Live"
    cache = root / "cache"
    target.mkdir()
    cache.mkdir()
    manifest = {
        "updatedAt": "test",
        "required": [
            {
                "name": "test.txt",
                "url": "https://example.invalid/test.txt",
                "size": 4,
                "md5": "098f6bcd4621d373cade4e832627b4f6",
            }
        ],
    }
    (cache / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (target / "test.txt").write_bytes(b"test")
    result = subprocess.run(
        [
            "python3",
            "scripts/sync-game.py",
            "--check-only",
            "--manifest-url",
            (cache / "manifest.json").as_uri(),
            str(target),
            str(cache),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Already up to date: test.txt" in result.stdout
    assert "SWG Live fully verified: 1 file." in result.stdout
    (target / "test.txt").write_bytes(b"bad!")
    result = subprocess.run(
        [
            "python3",
            "scripts/sync-game.py",
            "--check-only",
            "--manifest-url",
            (cache / "manifest.json").as_uri(),
            str(target),
            str(cache),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "SWG Live is out of date: test.txt" in result.stderr

    # Offline: a failed manifest refresh falls back to the cached manifest.
    (target / "test.txt").write_bytes(b"test")
    result = subprocess.run(
        [
            "python3",
            "scripts/sync-game.py",
            "--check-only",
            "--manifest-url",
            (cache / "missing.json").as_uri(),
            str(target),
            str(cache),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "using the cached copy" in result.stderr
    assert "SWG Live fully verified: 1 file." in result.stdout

    # Restore the corrupt file: the mocked run below must exercise a download.
    (target / "test.txt").write_bytes(b"bad!")

    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("sync_game", "scripts/sync-game.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def fake_download(url, destination, resume=True):
        if destination.name != "manifest.json":
            destination.write_bytes(b"test")

    output = io.StringIO()
    with patch.object(module, "download", fake_download), patch.object(
        sys, "argv", ["sync-game.py", str(target), str(cache)]
    ), contextlib.redirect_stdout(output):
        module.main()
    assert "verified – Total 100 % (0.0 MB of 0.0 MB)" in output.getvalue()
    assert "SWG Live fully synchronized: 1 file." in output.getvalue()
PY

# scale reset removes the override instead of pinning it to 1.0.
sandbox bash -c '
  set -Eeuo pipefail
  mkdir -p "$HOME/project/config"
  cp -a bin scripts "$HOME/project/"
  cp -a config/default.env config/local.env.example "$HOME/project/config/"
  cd "$HOME/project"
  ./bin/swg-infinity scale 1.5 >/dev/null
  grep -Fxq "SWG_LAUNCHER_SCALE=1.5" config/local.env
  ./bin/swg-infinity scale reset >/dev/null
  ! grep -q "^SWG_LAUNCHER_SCALE=" config/local.env
'

sandbox python3 - <<'PY'
import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("steam_add", "scripts/steam-add.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

assert module.next_shortcut_id({}) == "0"
assert module.next_shortcut_id({"0": {}, "1": {}}) == "2"
assert module.next_shortcut_id({"0": {}, "2": {}}) == "3"

with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    userdir = root / "userdata" / "12345"
    (userdir / "config").mkdir(parents=True)
    (userdir / "config" / "shortcuts.vdf").write_bytes(
        module.write_object(
            {"shortcuts": {"0": {"AppName": "Other", "appid": 1}, "2": {"AppName": "Gap", "appid": 2}}}
        )
    )
    module.STEAM_ROOTS = (root,)
    sys.argv = ["steam-add.py", "--name", "SWG Infinity", "--exe", "/usr/bin/true", "--start-dir", "/tmp"]
    module.main()
    shortcuts = module.load(userdir / "config" / "shortcuts.vdf")["shortcuts"]
    assert shortcuts["0"]["AppName"] == "Other"
    assert shortcuts["2"]["AppName"] == "Gap"
    assert shortcuts["3"]["AppName"] == "SWG Infinity"

    for name, expected in (("SWG Infinity", 0), ("Missing", 1)):
        sys.argv = ["steam-add.py", "--name", name, "--exists"]
        try:
            module.main()
        except SystemExit as error:
            assert error.code == expected, name
        else:
            raise AssertionError("--exists did not exit")
PY

sandbox python3 - <<'PY'
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("desktop_add", "scripts/desktop-add.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def run(*arguments):
    sys.argv = ["desktop-add.py", *arguments]
    module.main()


with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    executable = root / "bin dir" / "swg-infinity"
    executable.parent.mkdir(parents=True)
    executable.write_text("#!/bin/sh\n", encoding="utf-8")
    applications = root / "applications"
    config = root / "config"
    config.mkdir()
    (config / "user-dirs.dirs").write_text(
        'XDG_DESKTOP_DIR="$HOME/Schreibtisch"\n', encoding="utf-8"
    )
    os.environ["XDG_CONFIG_HOME"] = str(config)
    common = ["--exe", str(executable), "--applications-dir", str(applications)]

    run(*common)
    normal = applications / "swg-infinity.desktop"
    quick = applications / "swg-infinity-quick.desktop"
    assert normal.is_file() and quick.is_file()
    normal_text = normal.read_text(encoding="utf-8")
    quick_text = quick.read_text(encoding="utf-8")
    quoted = f'"{executable}"'
    assert "Name=SWG Infinity\n" in normal_text
    assert "Name[de]=SWG Infinity\n" in normal_text
    assert f"Exec={quoted} start\n" in normal_text
    assert "SWG_SKIP_UPDATE_CHECK" not in normal_text
    assert "Name[de]=SWG Infinity (Schnellstart)\n" in quick_text
    assert f"Exec=env SWG_SKIP_UPDATE_CHECK=1 {quoted} start\n" in quick_text

    for expected in (0, 1):
        if expected == 1:
            quick.unlink()
        try:
            run(*common, "--exists")
        except SystemExit as error:
            assert error.code == expected, error.code
        else:
            raise AssertionError("--exists did not exit")

    run(*common, "--desktop")
    desktop = Path.home() / "Schreibtisch"
    assert (desktop / "swg-infinity.desktop").is_file()
    assert os.access(desktop / "swg-infinity.desktop", os.X_OK)

    run(*common, "--desktop", "--remove")
    assert not normal.exists() and not quick.exists()
    assert not (desktop / "swg-infinity.desktop").exists()
PY

sandbox python3 - <<'PY'
import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("prepare_tls_proxy", "scripts/prepare-tls-proxy.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

# smoke: module imports, main exists
assert hasattr(module, "main")
print("prepare-tls-proxy import OK")
PY

sandbox python3 - <<'PY'
import os
import pty
import subprocess

for answer, expected in (("y", 0), ("yes", 0), ("j", 0), ("ja", 0), ("n", 1)):
    master, slave = pty.openpty()
    env = os.environ.copy()
    env.update(DISPLAY="", WAYLAND_DISPLAY="")
    process = subprocess.Popen(
        ["bash", "-c", "source bin/swg-infinity help >/dev/null; ask_yes_no Continue?"],
        stdin=slave, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env,
    )
    os.close(slave)
    os.write(master, (answer + "\n").encode())
    assert process.wait(timeout=10) == expected, answer
    os.close(master)
PY

# Regression test (review findings H1, M1): a complete run must leave a Wine
# prefix, runners, UMU installations and XDG directories untouched even when
# the environment points the tests at them.
if [[ -z "${SWG_TEST_ISOLATION_CHECK:-}" ]]; then
  outside="$(mktemp -d "${test_home}/outside.XXXXXX")"
  runner="lutris/runners/wine/SWG-Proton-11.0-13-patched"
  files=(
    "home/.local/bin/umu-run"
    "home/Games/swg-infinity/system.reg" "home/Games/swg-infinity/user.reg" "home/Games/swg-infinity/userdef.reg"
    "xdg-cache/swg-infinity-linux/keep" "xdg-state/keep" "xdg-config/keep"
    "prefix/system.reg" "prefix/user.reg" "prefix/userdef.reg"
  )
  for root in "home/.local/share" "xdg-data"; do
    for file in "${runner}/proton" "${runner}/files/bin/wine" "${runner}/files/bin/wineserver" "lutris/runtime/umu/umu-run"; do
      files+=("${root}/${file}")
    done
  done
  for file in "${files[@]}"; do
    mkdir -p "${outside}/$(dirname "${file}")"
    printf 'keep\n' > "${outside}/${file}"
  done
  chmod +x "${outside}/home/.local/bin/umu-run" "${outside}/xdg-data/lutris/runtime/umu/umu-run"

  snapshot() {
    (cd "${outside}" && find . | LC_ALL=C sort && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum)
  }
  snapshot > "${test_home}/outside.before"

  if ! env -i \
    PATH="${PATH:-/usr/bin:/bin}" HOME="${outside}/home" TMPDIR="${test_home}" \
    WINEPREFIX="${outside}/prefix" \
    XDG_DATA_HOME="${outside}/xdg-data" XDG_CACHE_HOME="${outside}/xdg-cache" \
    XDG_STATE_HOME="${outside}/xdg-state" XDG_CONFIG_HOME="${outside}/xdg-config" \
    SWG_PREFIX="${outside}/home/Games/swg-infinity" \
    SWG_UMU_RUN="${outside}/xdg-data/lutris/runtime/umu/umu-run" \
    SWG_LUTRIS_RUNNER_DIR="${outside}/xdg-data/lutris/runners/wine" \
    SWG_TEST_ISOLATION_CHECK=1 \
    bash tests/run.sh > "${test_home}/outside.log" 2>&1; then
    cat "${test_home}/outside.log" >&2
    echo "Isolation check failed: the run with a foreign WINEPREFIX and XDG directories did not pass." >&2
    exit 1
  fi
  snapshot > "${test_home}/outside.after"
  if ! cmp --silent "${test_home}/outside.before" "${test_home}/outside.after"; then
    diff "${test_home}/outside.before" "${test_home}/outside.after" >&2 || true
    echo "Isolation check failed: the run changed files outside its test directory." >&2
    exit 1
  fi
  echo "Isolation check passed: WINEPREFIX, runners, UMU installations and XDG directories were left untouched."
fi

if grep -RIn '/home/ano/' . --exclude-dir=.git --exclude='*.log' --exclude='run.sh'; then
  echo "Hardcoded user path found." >&2
  exit 1
fi

sandbox ./bin/swg-infinity --help >/dev/null
echo "All tests passed."
