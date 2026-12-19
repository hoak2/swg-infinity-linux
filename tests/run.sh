#!/usr/bin/env bash

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

for script in bin/swg-infinity install.sh scripts/lib/common.sh tests/run.sh; do
  bash -n "${script}"
done

test_home="$(mktemp -d)"
trap 'rm -rf -- "${test_home}"' EXIT
HOME="${test_home}" bash -c '
  source bin/swg-infinity help >/dev/null
  install_user_command
  install_user_command
'
(cd "${test_home}" && HOME="${test_home}" ./.local/bin/swg-infinity help >/dev/null)
rm "${test_home}/.local/bin/swg-infinity"
printf 'existing\n' > "${test_home}/.local/bin/swg-infinity"
HOME="${test_home}" bash -c 'source bin/swg-infinity help >/dev/null; install_user_command'
grep -Fxq existing "${test_home}/.local/bin/swg-infinity"

# Exercise the real package selection without running dnf or requiring Fedora.
bash -c '
  source bin/swg-infinity help >/dev/null
  check_fedora() { :; }
  require_command() { :; }
  step=0
  run_as_root() {
    step=$((step + 1))
    if [[ "$step" == 1 ]]; then
      [[ "$*" == "dnf -y upgrade --refresh" ]]
      return
    fi
    [[ "$step" == 2 ]] || return 1
    [[ "$1" == dnf && "$2" == -y && "$3" == install ]] || return 1
    shift 3
    for package in glibc.i686 gnutls.i686 freetype.x86_64 freetype.i686 mesa-libGL.i686 mesa-dri-drivers.i686 mesa-vulkan-drivers.i686 vulkan-loader.i686; do
      printf "%s\n" "$@" | grep -Fxq "$package" || return 1
    done
  }
  install_packages
  [[ "$step" == 2 ]]
'

# A failed upgrade must stop setup before package installation.
if bash -c '
  source bin/swg-infinity help >/dev/null
  check_fedora() { :; }
  require_command() { :; }
  run_as_root() {
    [[ "$*" == "dnf -y upgrade --refresh" ]] || exit 99
    return 1
  }
  install_packages
' >"${test_home}/package-error.log" 2>&1; then
  echo "Package upgrade failure did not stop setup" >&2
  exit 1
else
  status=$?
  [[ "${status}" == 1 ]] || exit "${status}"
  grep -Fq "Fedora package upgrade failed" "${test_home}/package-error.log"
fi

if bash -c '
  source bin/swg-infinity help >/dev/null
  check_fedora() { :; }
  require_command() { :; }
  run_as_root() {
    if [[ "$*" == "dnf -y upgrade --refresh" ]]; then return 0; fi
    [[ "$1" == dnf && "$2" == -y && "$3" == install ]] || exit 99
    return 1
  }
  install_packages
' >"${test_home}/package-error.log" 2>&1; then
  echo "Package installation failure did not stop setup" >&2
  exit 1
else
  status=$?
  [[ "${status}" == 1 ]] || exit "${status}"
  grep -Fq "Fedora package installation failed" "${test_home}/package-error.log"
fi

python3 - <<'PY'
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
    (proxy_prefix / "system.reg").write_text("", encoding="utf-8")
    for _ in range(2):
        subprocess.run(
            ["python3", "scripts/prepare-tls-proxy.py", str(temporary_path / "tls"), str(proxy_prefix)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    proxy_text = (proxy_prefix / "user.reg").read_text(encoding="utf-8")
    assert proxy_text.count("Internet Settings]") == 1 and '"a"="b"' in proxy_text
PY

python3 - "${ROOT}" <<'PY'
import pathlib
import sys

import yaml

root = pathlib.Path(sys.argv[1])
config = yaml.safe_load((root / "lutris/swg-infinity.yml").read_text(encoding="utf-8"))

assert config["runner"] == "wine"
assert config["game"]["prefix"] == "$GAMEDIR"
assert config["game"]["exe"] == "$GAMEDIR/drive_c/SWGInfinity/infinity-launcher.exe"
assert config["wine"]["version"] == "custom"
assert config["wine"]["custom_wine_path"] == "$SWG_WINE_BIN"
assert config["wine"]["fsync"] is False
assert config["system"]["gamemode"] is False
assert config["wine"]["MouseWarpOverride"] == "disable"
assert config["system"]["env"]["PROTON_NO_FSYNC"] == "1"
assert config["system"]["env"]["WINEFSYNC"] == "0"
assert config["system"]["env"]["HTTPS_PROXY"] == "http://127.0.0.1:18080"
assert config["system"]["env"]["WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"] == "$SWG_WEBVIEW2_DIR"
assert config["game"]["exe"] == "$GAMEDIR/drive_c/SWGInfinity/infinity-launcher.exe"
PY

python3 - <<'PY'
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

    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("sync_game", "scripts/sync-game.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def fake_download(url, destination):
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

python3 - <<'PY'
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

python3 -m unittest discover -s tests -p test_tls_proxy_lock.py

if grep -RIn '/home/ano/' . --exclude-dir=.git --exclude='*.log' --exclude='run.sh'; then
  echo "Hardcoded user path found." >&2
  exit 1
fi

./bin/swg-infinity --help >/dev/null
echo "All tests passed."
