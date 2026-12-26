#!/usr/bin/env bash
# Transfer only committed project files to two test VMs as a Git bundle.
# No credentials, config/local.env, logs, caches or untracked files are copied.
# VM addresses, user and key come from config/local-test.env (not tracked) or
# from environment variables, which take precedence.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Remember variables set in the environment so config/local-test.env does not
# overwrite them.
_ENV_OVERRIDES=()
for _var in SWG_VM_GNOME SWG_VM_KDE SWG_SSH_USER SWG_SSH_KEY SWG_REMOTE_DIR SWG_REMOTE_STAGE_DIR; do
  if [[ -n "${!_var:-}" ]]; then
    _ENV_OVERRIDES+=("${_var}=${!_var}")
  fi
done
CONFIG_FILE="${ROOT}/config/local-test.env"
if [[ -r "${CONFIG_FILE}" ]]; then
  # shellcheck source=/dev/null
  source "${CONFIG_FILE}"
fi
if ((${#_ENV_OVERRIDES[@]})); then
  for _pair in "${_ENV_OVERRIDES[@]}"; do
    printf -v "${_pair%%=*}" '%s' "${_pair#*=}"
  done
fi

SSH_KEY="${SWG_SSH_KEY:-${HOME}/.ssh/id_ed25519}"
SSH_USER="${SWG_SSH_USER:-$(id -un)}"
REMOTE_DIR="${SWG_REMOTE_DIR:-swg-infinity-linux}"
REMOTE_STAGE_DIR="${SWG_REMOTE_STAGE_DIR:-.cache/swg-test-transfer}"
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: scripts/transfer-to-vms.sh [--dry-run]

Erstellt ein Git-Bundle des aktuellen, sauberen Branches und überträgt es per
SSH/SCP auf zwei Test-VMs. Zugangsdaten, config/local.env, Logs, Caches und
nicht committete Dateien werden nicht übertragen.

Die VM-Adressen stehen nicht im Repository. Werte kommen aus
config/local-test.env (nicht eingecheckt; Vorlage:
config/local-test.env.example) oder aus Umgebungsvariablen, die Vorrang haben.

Umgebungsvariablen:
  SWG_VM_GNOME, SWG_VM_KDE   Hostnamen oder IP-Adressen der beiden VMs (Pflicht)
  SWG_SSH_USER               SSH-Benutzer (Standard: aktueller Benutzer)
  SWG_SSH_KEY                SSH-Schlüssel (Standard: ~/.ssh/id_ed25519)
  SWG_REMOTE_DIR             Zielordner im Home (Standard: swg-infinity-linux)
  SWG_REMOTE_STAGE_DIR       Temporärer Ordner auf der VM
                             (Standard: .cache/swg-test-transfer)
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

[[ -n "${SWG_VM_GNOME:-}" && -n "${SWG_VM_KDE:-}" ]] \
  || die "SWG_VM_GNOME und SWG_VM_KDE fehlen. config/local-test.env anlegen (Vorlage: config/local-test.env.example) oder Umgebungsvariablen setzen."
VMS=("${SWG_VM_GNOME}" "${SWG_VM_KDE}")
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
