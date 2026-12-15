#!/usr/bin/env bash

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

for script in bin/swg-infinity scripts/lib/common.sh scripts/winetricks-kdialog tests/run.sh; do
  bash -n "${script}"
done
python3 - <<'PY'
from pathlib import Path

compile(Path("scripts/register-lutris.py").read_text(encoding="utf-8"), "register-lutris.py", "exec")
PY

python3 - "${ROOT}" <<'PY'
import pathlib
import sys

import yaml

root = pathlib.Path(sys.argv[1])
config = yaml.safe_load((root / "lutris/swg-infinity.yml").read_text(encoding="utf-8"))

assert config["game_slug"] == "swg-infinity"
assert config["wine"]["version"] == "GE-Proton10-34"
assert config["wine"]["fsync"] is False
assert config["wine"]["MouseWarpOverride"] == "disable"
assert config["system"]["env"]["PROTON_NO_FSYNC"] == "1"
assert config["system"]["env"]["WINEFSYNC"] == "0"
assert config["game"]["exe"] == "$GAMEDIR/drive_c/SWGInfinity/infinity-launcher.exe"
PY

if grep -RIn '/home/ano/' . --exclude-dir=.git --exclude='*.log' --exclude='run.sh'; then
  echo "Hardcodierter Benutzerpfad gefunden." >&2
  exit 1
fi

./bin/swg-infinity --help >/dev/null
echo "Alle Tests bestanden."
