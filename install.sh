#!/usr/bin/env bash
# One-line installation for SWG Infinity on Linux (Fedora, Debian/Ubuntu, Arch, SUSE):
#   curl -fsSL https://raw.githubusercontent.com/hoak2/swg-infinity-linux/main/install.sh | bash
# Clone (or update) the repository and run "bin/swg-infinity setup".
set -euo pipefail

REPO_URL="${SWG_REPO_URL:-https://github.com/hoak2/swg-infinity-linux.git}"
TARGET_DIR="${SWG_INSTALL_DIR:-${HOME}/swg-infinity-linux}"

log() { printf '[swg-infinity-install] %s\n' "$*"; }
die() { printf '[swg-infinity-install] ERROR: %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -ne 0 ]] || die "Please do not run as root."
[[ -r /etc/os-release ]] || die "This script is intended for Fedora, Debian/Ubuntu, Arch or SUSE."
os_id="$(. /etc/os-release && printf '%s' "${ID:-}")"
os_id_like="$(. /etc/os-release && printf '%s' "${ID_LIKE:-}")"
case " ${os_id} ${os_id_like} " in
  *" fedora "*|*" rhel "*|*" centos "*) distro_family="fedora" ;;
  *" ubuntu "*|*" debian "*|*" linuxmint "*) distro_family="debian" ;;
  *" arch "*|*" cachyos "*|*" endeavouros "*|*" manjaro "*) distro_family="arch" ;;
  *" suse "*|*" opensuse "*) distro_family="suse" ;;
  *) die "This script is intended for Fedora, Debian/Ubuntu, Arch or SUSE, detected: ${os_id:-unknown}." ;;
esac
command -v curl >/dev/null 2>&1 || die "curl is missing."

if ! command -v git >/dev/null 2>&1; then
  if [[ -e /run/ostree-booted ]]; then
    die "git is missing. On immutable systems install it with 'rpm-ostree install git', reboot and run this script again."
  fi
  command -v pkexec >/dev/null 2>&1 || die "git is missing, and so is pkexec to install it."
  log "Installing git ..."
  case "${distro_family}" in
    fedora) pkexec dnf -y install git ;;
    debian) pkexec apt-get update && pkexec apt-get install -y git ;;
    arch) pkexec pacman -S --needed --noconfirm git ;;
    suse) pkexec zypper --non-interactive install git ;;
  esac
fi

if [[ -d "${TARGET_DIR}/.git" ]]; then
  log "Updating ${TARGET_DIR} ..."
  git -C "${TARGET_DIR}" pull --ff-only
elif [[ -e "${TARGET_DIR}" ]]; then
  die "${TARGET_DIR} already exists and is not a Git repository."
else
  log "Cloning into ${TARGET_DIR} ..."
  git clone "${REPO_URL}" "${TARGET_DIR}"
fi

cd "${TARGET_DIR}"
exec ./bin/swg-infinity setup
