#!/usr/bin/env bash

set -Eeuo pipefail

SWG_PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly SWG_PROJECT_DIR

if [[ -f "${SWG_PROJECT_DIR}/config/local.env" ]] && [[ -z "${SWG_DISABLE_LOCAL_ENV:-}" ]]; then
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
SWG_LAUNCHER_CACHE="${SWG_CACHE_DIR}/Infinity-Launcher-Setup.exe"
SWG_PROTON_CACHE="${SWG_CACHE_DIR}/${SWG_WINE_VERSION}.tar.xz"
SWG_UMU_CACHE="${SWG_CACHE_DIR}/umu-launcher-${SWG_UMU_VERSION}-zipapp.tar"
SWG_WEBVIEW2_CACHE="${SWG_CACHE_DIR}/webview2-fixed.zip"
SWG_WEBVIEW2_MARKER="${SWG_STATE_DIR}/webview2-installed"
SWG_LAUNCHER_HASH="${SWG_STATE_DIR}/launcher-installed.sha256"

readonly SWG_RUNNER_DIR SWG_WINE_BIN SWG_WINESERVER_BIN SWG_LAUNCHER_EXE
readonly SWG_STATE_DIR SWG_CACHE_DIR SWG_LAUNCHER_CACHE SWG_PROTON_CACHE SWG_UMU_CACHE
readonly SWG_WEBVIEW2_CACHE SWG_WEBVIEW2_MARKER SWG_LAUNCHER_HASH

log() {
  printf '[swg-infinity] %s\n' "$*"
}

STEP_TOTAL=0
STEP_CURRENT=0

# Run a function as a numbered step: run_step "Title" function
run_step() {
  local title="$1"
  shift
  STEP_CURRENT=$((STEP_CURRENT + 1))
  log "[Step ${STEP_CURRENT}/${STEP_TOTAL}] ${title}"
  "$@"
}

warn() {
  printf '[swg-infinity] WARN: %s\n' "$*" >&2
}

die() {
  printf '[swg-infinity] ERROR: %s\n' "$*" >&2
  exit 1
}

require_command() {
  command -v "$1" >/dev/null 2>&1 || die "Required program is missing: $1"
}

# Print the UMU launcher installed by Lutris (or from PATH), if available.
find_umu_run() {
  local candidate
  for candidate in \
    "${SWG_UMU_RUN:-}" \
    "${HOME}/.local/bin/umu-run" \
    "${SWG_XDG_DATA_HOME}/lutris/runtime/umu/umu-run" \
    "${SWG_XDG_DATA_HOME}/lutris/runtime/umu/umu_run.py"; do
    if [[ -n "${candidate}" && -x "${candidate}" ]]; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done
  command -v umu-run 2>/dev/null
}

# True on immutable/atomic systems (Fedora Atomic, Bazzite, Silverblue, ...).
is_ostree() {
  [[ -e /run/ostree-booted ]]
}

# Print the project version from the newest released CHANGELOG heading.
swg_version() {
  local version=""
  if [[ -r "${SWG_PROJECT_DIR}/CHANGELOG.md" ]]; then
    version="$(awk '/^## v/ { sub(/^## v/, ""); sub(/[[:space:]].*/, ""); print; exit }' "${SWG_PROJECT_DIR}/CHANGELOG.md")"
  fi
  printf '%s\n' "${version:-unknown}"
}

# Lutris keeps game configs in ~/.config/lutris if that directory exists and
# in ~/.local/share/lutris otherwise (lutris/settings.py).
lutris_config_games_dir() {
  if [[ -d "${SWG_XDG_CONFIG_HOME}/lutris" ]]; then
    printf '%s\n' "${SWG_XDG_CONFIG_HOME}/lutris/games"
  else
    printf '%s\n' "${SWG_XDG_DATA_HOME}/lutris/games"
  fi
}

run_as_root() {
  if [[ "${EUID}" -eq 0 ]]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
    sudo "$@"
  elif command -v pkexec >/dev/null 2>&1; then
    pkexec "$@"
  else
    die "pkexec or passwordless sudo is required to install packages."
  fi
}

# Download a file with curl. Resuming is the default and is right for large,
# versioned archives; pass "no" for URLs whose content changes in place
# (manifests, the launcher), where a stale .part file would corrupt the result.
download_file() {
  local url="$1"
  local destination="$2"
  local resume="${3:-yes}"
  local temporary="${destination}.part"
  local -a options=(
    --fail --location --retry 3 --retry-all-errors
    --connect-timeout 20 --output "${temporary}"
  )

  mkdir -p "$(dirname "${destination}")"
  if [[ "${resume}" == yes ]]; then
    # A stale or already complete .part file makes curl fail with a range
    # error on every later run: start over once, without resuming.
    if ! curl "${options[@]}" --continue-at - "${url}"; then
      rm -f -- "${temporary}"
      curl "${options[@]}" "${url}" \
        || { rm -f -- "${temporary}"; return 1; }
    fi
  else
    rm -f -- "${temporary}"
    curl "${options[@]}" "${url}" \
      || { rm -f -- "${temporary}"; return 1; }
  fi
  mv "${temporary}" "${destination}"
}

ensure_dirs() {
  mkdir -p "${SWG_PREFIX}" "${SWG_STATE_DIR}" "${SWG_CACHE_DIR}"
}
