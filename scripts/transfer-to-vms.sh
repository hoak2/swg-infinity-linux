#!/usr/bin/env bash
# Transfer only committed project files to both Fedora test VMs as a Git bundle.
# No credentials, config/local.env, logs, caches or untracked files are copied.
# The default addresses, user and key name are the maintainer's local test
# configuration, not part of the project configuration. Override them with the
# environment variables listed in the usage text.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SSH_KEY="${SWG_SSH_KEY:-${HOME}/.ssh/swg-test_ed25519}"
SSH_USER="${SWG_SSH_USER:-swgtest}"
REMOTE_DIR="${SWG_REMOTE_DIR:-swg-infinity-linux}"
REMOTE_STAGE_DIR="${SWG_REMOTE_STAGE_DIR:-.cache/swg-test-transfer}"
VMS=("${SWG_VM_GNOME:-192.168.122.63}" "${SWG_VM_KDE:-192.168.122.118}")
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: scripts/transfer-to-vms.sh [--dry-run]

Erstellt ein Git-Bundle des aktuellen, sauberen Branches und überträgt es per
SSH/SCP auf swg-test-gnome und swg-test-kde. Zugangsdaten, config/local.env,
Logs, Caches und nicht committete Dateien werden nicht übertragen.

Die Standardwerte für Adressen, Benutzer und Schlüssel sind die lokale
Testkonfiguration des Maintainers. Für eigene VMs die Variablen unten setzen.

Umgebungsvariablen:
  SWG_VM_GNOME, SWG_VM_KDE   IP-Adressen der VMs
  SWG_SSH_USER               SSH-Benutzer (Standard: swgtest)
  SWG_SSH_KEY                SSH-Schlüssel (Standard: ~/.ssh/swg-test_ed25519)
  SWG_REMOTE_DIR             Zielordner im Home (Standard: swg-infinity-linux)
EOF
}

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

while (($#)); do
  case "$1" in
    --dry-run) DRY_RUN=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done

[[ -r "$SSH_KEY" ]] || die "SSH-Schlüssel nicht lesbar: $SSH_KEY"
for command in git ssh scp sha256sum; do
  command -v "$command" >/dev/null 2>&1 || die "Benötigtes Programm fehlt: $command"
done

cd "$ROOT"
BRANCH="$(git symbolic-ref --short -q HEAD)" || die "HEAD ist kein Branch."
[[ -z "$(git status --porcelain=v1 --untracked-files=no)" ]] \
  || die "Es gibt nicht committete Änderungen an verfolgten Dateien."

REPO_URL="$(git remote get-url origin)"
[[ "$REPO_URL" =~ ^https?://[^/@]+@ ]] && die "Origin-URL enthält Zugangsdaten."

if git ls-tree -r --name-only HEAD \
  | grep -Eq '(^|/)(local\.env|\.env|\.env\..*|id_rsa|id_ed25519|.*\.pem|.*\.key)$'; then
  die "Verdächtige Datei ist im Commit enthalten; Übertragung abgebrochen."
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf -- "$TMP_DIR"' EXIT
BUNDLE="${TMP_DIR}/swg-infinity-linux.bundle"

git bundle create "$BUNDLE" "refs/heads/${BRANCH}" >/dev/null
git bundle verify "$BUNDLE" >/dev/null
BUNDLE_SHA256="$(sha256sum "$BUNDLE" | awk '{print $1}')"
COMMIT_SHORT="$(git rev-parse --short HEAD)"

SSH_OPTS=(
  -o BatchMode=yes
  -o IdentitiesOnly=yes
  -o StrictHostKeyChecking=yes
  -o ConnectTimeout=10
  -i "$SSH_KEY"
)

for host in "${VMS[@]}"; do
  target="${SSH_USER}@${host}"
  printf 'Prüfe SSH-Verbindung zu %s ...\n' "$target"
  ssh "${SSH_OPTS[@]}" "$target" true

  if "$DRY_RUN"; then
    ssh "${SSH_OPTS[@]}" "$target" bash -s -- "$REMOTE_DIR" <<'REMOTE'
set -eu
dir="$1"
if [ -d "$dir/.git" ]; then
  printf 'Ziel: ~/%s (Git-Repo vorhanden)\n' "$dir"
else
  printf 'Ziel: ~/%s (wird bei Übertragung geklont)\n' "$dir"
fi
REMOTE
    printf '[dry-run] %s @ %s -> %s:%s (Bundle-SHA256 %s)\n' \
      "$BRANCH" "$COMMIT_SHORT" "$target" "$REMOTE_DIR" "${BUNDLE_SHA256:0:12}"
    continue
  fi

  ssh "${SSH_OPTS[@]}" "$target" bash -s -- "${REMOTE_STAGE_DIR}" <<'REMOTE'
mkdir -p "${HOME}/$1"
REMOTE
  scp "${SSH_OPTS[@]}" "$BUNDLE" \
    "${target}:${REMOTE_STAGE_DIR}/swg-infinity-linux.bundle"
  printf '%s  swg-infinity-linux.bundle\n' "$BUNDLE_SHA256" \
    | ssh "${SSH_OPTS[@]}" "$target" "cd \"\$HOME/${REMOTE_STAGE_DIR}\" && sha256sum -c -"

  ssh "${SSH_OPTS[@]}" "$target" bash -s -- \
    "$REMOTE_DIR" "$BRANCH" "${REMOTE_STAGE_DIR}/swg-infinity-linux.bundle" "$REPO_URL" <<'REMOTE'
set -eu
dir="$1"
branch="$2"
bundle="${HOME}/$3"
repo_url="$4"

if [ -d "$dir/.git" ]; then
  if [ -n "$(git -C "$dir" status --porcelain)" ]; then
    printf 'ERROR: %s hat lokale Änderungen; Abbruch.\n' "$dir" >&2
    exit 1
  fi
  git -C "$dir" fetch --quiet "$bundle" \
    "refs/heads/${branch}:refs/remotes/transfer/${branch}"
  git -C "$dir" checkout --quiet -B "$branch" "refs/remotes/transfer/${branch}"
else
  if [ -e "$dir" ]; then
    printf 'ERROR: %s existiert, ist aber kein Git-Repository.\n' "$dir" >&2
    exit 1
  fi
  git clone --quiet --branch "$branch" "$bundle" "$dir"
  git -C "$dir" remote set-url origin "$repo_url"
fi

printf 'Bereit: ~/%s (%s @ %s)\n' \
  "$dir" "$branch" "$(git -C "$dir" rev-parse --short HEAD)"
REMOTE
done
