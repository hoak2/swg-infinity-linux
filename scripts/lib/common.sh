#!/usr/bin/env bash

set -Eeuo pipefail

SWG_PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly SWG_PROJECT_DIR

if [[ -f "${SWG_PROJECT_DIR}/config/local.env" ]]; then
  # shellcheck source=../../config/local.env
  source "${SWG_PROJECT_DIR}/config/local.env"
fi
# shellcheck source=../../config/default.env
source "${SWG_PROJECT_DIR}/config/default.env"

SWG_RUNNER_DIR="${SWG_LUTRIS_RUNNER_DIR}/${SWG_WINE_VERSION}"
SWG_WINE_BIN="${SWG_RUNNER_DIR}/files/bin/wine"
SWG_WINESERVER_BIN="${SWG_RUNNER_DIR}/files/bin/wineserver"
SWG_LAUNCHER_EXE="${SWG_PREFIX}/drive_c/SWGInfinity/infinity-launcher.exe"
SWG_STATE_DIR="${SWG_XDG_STATE_HOME}/swg-infinity-linux"
SWG_CACHE_DIR="${SWG_XDG_CACHE_HOME}/swg-infinity-linux"
SWG_LOG_DIR="${SWG_PROJECT_DIR}/logs"
SWG_LAUNCHER_CACHE="${SWG_CACHE_DIR}/Infinity-Launcher-Setup.exe"
SWG_PROTON_CACHE="${SWG_CACHE_DIR}/${SWG_WINE_VERSION}.tar.xz"
SWG_WEBVIEW2_CACHE="${SWG_CACHE_DIR}/webview2-fixed.zip"
SWG_WEBVIEW2_MARKER="${SWG_STATE_DIR}/webview2-installed"
SWG_LAUNCHER_HASH="${SWG_STATE_DIR}/launcher-installed.sha256"

readonly SWG_RUNNER_DIR SWG_WINE_BIN SWG_WINESERVER_BIN SWG_LAUNCHER_EXE
readonly SWG_STATE_DIR SWG_CACHE_DIR SWG_LOG_DIR SWG_LAUNCHER_CACHE SWG_PROTON_CACHE
readonly SWG_WEBVIEW2_CACHE SWG_WEBVIEW2_MARKER SWG_LAUNCHER_HASH

log() {
  printf '[swg-infinity] %s\n' "$*"
}

warn() {
  printf '[swg-infinity] WARN: %s\n' "$*" >&2
}

die() {
  printf '[swg-infinity] ERROR: %s\n' "$*" >&2
  exit 1
}

require_command() {
  command -v "$1" >/dev/null 2>&1 || die "Benötigtes Programm fehlt: $1"
}

run_as_root() {
  if [[ "${EUID}" -eq 0 ]]; then
    "$@"
  elif command -v pkexec >/dev/null 2>&1; then
    pkexec "$@"
  else
    die "pkexec wird für die Paketinstallation benötigt."
  fi
}

download_file() {
  local url="$1"
  local destination="$2"
  local temporary="${destination}.part"

  mkdir -p "$(dirname "${destination}")"
  curl --fail --location --retry 3 --retry-all-errors \
    --connect-timeout 20 --continue-at - \
    --output "${temporary}" "${url}"
  mv "${temporary}" "${destination}"
}

download_release_parts() {
  local base_url="$1"
  local prefix="$2"
  local destination="$3"
  local part
  local temporary="${destination}.parts"

  rm -f "${temporary}"
  mkdir -p "$(dirname "${destination}")"
  for part in 00 01 02 03 04 05; do
    download_file "${base_url}/${prefix}.part.${part}" "${temporary}.${part}"
    cat "${temporary}.${part}" >> "${temporary}"
  done
  mv "${temporary}" "${destination}"
  rm -f "${temporary}".*
}

wine_environment() {
  export WINEPREFIX="${SWG_PREFIX}"
  export WINEARCH=win64
  export WINEDEBUG=-all
  export PROTON_NO_FSYNC=1
  export WINEFSYNC=0
  export WINEDLLOVERRIDES="mscoree=d;mshtml=d"
  export WINE="${SWG_WINE_BIN}"
  export WINELOADER="${SWG_WINE_BIN}"
  export WINESERVER="${SWG_WINESERVER_BIN}"
}

ensure_dirs() {
  mkdir -p "${SWG_PREFIX}" "${SWG_STATE_DIR}" "${SWG_CACHE_DIR}" "${SWG_LOG_DIR}"
}
