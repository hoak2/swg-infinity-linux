#!/usr/bin/env bash
# Setzt Tag und GitHub-Release "latest" auf den aktuellen Stand von main.
# Voraussetzung: gh (angemeldet) und ein gepushter main-Branch.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

branch="$(git rev-parse --abbrev-ref HEAD)"
[[ "${branch}" == main ]] || { echo "Bitte auf main ausführen." >&2; exit 1; }
git fetch -q origin main
[[ "$(git rev-parse HEAD)" == "$(git rev-parse origin/main)" ]] || {
  echo "main ist nicht mit origin/main synchron. Erst pushen oder pullen." >&2
  exit 1
}

short="$(git rev-parse --short HEAD)"
notes="Immer der aktuelle Stand von main (${short}). Stabile Versionen: siehe die übrigen Releases. Runner und WebView2 liegen unter v1.0.1."

git -c user.name="${GIT_AUTHOR_NAME:-$(git config user.name || echo release)}" \
    -c user.email="${GIT_AUTHOR_EMAIL:-$(git config user.email || echo release@localhost)}" \
    tag -f -a latest -m "latest" HEAD >/dev/null
git push -q -f origin refs/tags/latest

if gh release view latest >/dev/null 2>&1; then
  gh release edit latest --title "latest (aktueller Stand)" --notes "${notes}" --latest >/dev/null
else
  gh release create latest --title "latest (aktueller Stand)" --notes "${notes}" --latest --verify-tag >/dev/null
fi
echo "Release 'latest' zeigt auf ${short}."
