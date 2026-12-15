#!/usr/bin/env bash
# Einzeiler-Installation für SWG Infinity unter Fedora:
#   curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
# Klont (oder aktualisiert) das Repository und führt "bin/swg-infinity setup" aus.
set -euo pipefail

REPO_URL="${SWG_REPO_URL:-https://github.com/hoak2/swg-infinity-linux.git}"
TARGET_DIR="${SWG_INSTALL_DIR:-${HOME}/swg-infinity-linux}"

log() { printf '[swg-infinity-install] %s\n' "$*"; }
die() { printf '[swg-infinity-install] FEHLER: %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -ne 0 ]] || die "Bitte nicht als root ausführen."
[[ -r /etc/fedora-release ]] || die "Dieses Skript ist für Fedora gedacht."
command -v curl >/dev/null 2>&1 || die "curl fehlt."

if ! command -v git >/dev/null 2>&1; then
  command -v pkexec >/dev/null 2>&1 || die "git fehlt und pkexec zum Nachinstallieren ebenfalls."
  log "Installiere git ..."
  pkexec dnf -y install git
fi

if [[ -d "${TARGET_DIR}/.git" ]]; then
  log "Aktualisiere ${TARGET_DIR} ..."
  git -C "${TARGET_DIR}" pull --ff-only
elif [[ -e "${TARGET_DIR}" ]]; then
  die "${TARGET_DIR} existiert bereits und ist kein Git-Repository."
else
  log "Klone nach ${TARGET_DIR} ..."
  git clone "${REPO_URL}" "${TARGET_DIR}"
fi

cd "${TARGET_DIR}"
exec ./bin/swg-infinity setup
