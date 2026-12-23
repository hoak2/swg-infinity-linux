#!/usr/bin/env python3
"""Install the Lutris runtime components used by the Wine runner.

Lutris normally downloads DXVK, VKD3D-Proton, DXVK-NVAPI and D3D Extras on
its first graphical start. This helper does the same without a GUI: it
fetches the latest release of each component and unpacks it into
``~/.local/share/lutris/runtime/<component>/<version>/``.

Only the Python standard library is used. Nothing is downloaded when a
component is already installed (``--force`` overrides that).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

API = "https://api.github.com/repos/{repo}/releases/latest"

# Each component: GitHub repository, how to recognise its archive, and how the
# architecture directories are named inside the archive (Lutris expects
# x64/x32).
COMPONENTS = (
    {
        "name": "dxvk",
        "repo": "doitsujin/dxvk",
        "asset": lambda name: name.startswith("dxvk-") and name.endswith(".tar.gz"),
        "arch": {"x64": "x64", "x32": "x32"},
        "source_x86": False,
    },
    {
        "name": "vkd3d",
        "repo": "HansKristian-Work/vkd3d-proton",
        "asset": lambda name: name.startswith("vkd3d-proton-") and name.endswith(".tar.zst"),
        "arch": {"x64": "x64", "x32": "x86"},
        "source_x86": True,
    },
    {
        "name": "dxvk-nvapi",
        "repo": "jp7677/dxvk-nvapi",
        "asset": lambda name: name.startswith("dxvk-nvapi-") and name.endswith(".tar.gz"),
        "arch": {"x64": "x64", "x32": "x32"},
        "source_x86": False,
    },
    {
        "name": "d3d_extras",
        "repo": "lutris/d3d_extras",
        "asset": lambda name: name.endswith(".tar.xz"),
        "arch": {"x64": "x64", "x32": "x32"},
        "source_x86": False,
    },
)


def log(message: str) -> None:
    print(f"[lutris-runtime] {message}", flush=True)


def latest_release(repo: str) -> dict:
    request = urllib.request.Request(API.format(repo=repo), headers={"User-Agent": "swg-infinity-linux"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def installed_versions(component_dir: Path) -> list[Path]:
    if not component_dir.is_dir():
        return []
    return [path for path in component_dir.iterdir() if (path / "x64").is_dir() and (path / "x32").is_dir()]


def extract(archive: Path, destination: Path) -> None:
    try:
        with tarfile.open(archive) as tar:
            tar.extractall(destination, filter="data")
    except tarfile.TarError:
        # Older Python versions cannot read zstd archives.
        subprocess.run(["tar", "-xf", str(archive), "-C", str(destination)], check=True)


def install_component(component: dict, runtime_dir: Path, force: bool) -> None:
    name = component["name"]
    component_dir = runtime_dir / name
    versions = installed_versions(component_dir)
    if versions and not force:
        log(f"{name}: already present ({versions[0].name})")
        return

    release = latest_release(component["repo"])
    asset = next((item for item in release.get("assets", []) if component["asset"](item["name"])), None)
    if asset is None:
        raise RuntimeError(f"{name}: no matching asset in {release.get('tag_name')}")

    log(f"{name}: downloading {asset['name']} ({release['tag_name']})")
    with tempfile.TemporaryDirectory() as temporary:
        temporary_path = Path(temporary)
        archive = temporary_path / asset["name"]
        urllib.request.urlretrieve(asset["browser_download_url"], archive)
        extracted = temporary_path / "extracted"
        extracted.mkdir()
        extract(archive, extracted)

        roots = [path for path in extracted.iterdir() if path.is_dir()]
        if len(roots) == 1:
            root = roots[0]
        elif (extracted / component["arch"]["x64"]).is_dir():
            # Some archives (dxvk-nvapi) have no top-level directory.
            root = extracted
        else:
            raise RuntimeError(f"{name}: unexpected archive layout")

        version_dir = component_dir / release["tag_name"]
        if version_dir.exists():
            shutil.rmtree(version_dir)
        version_dir.mkdir(parents=True)
        for target, source in component["arch"].items():
            source_dir = root / source
            if not source_dir.is_dir():
                raise RuntimeError(f"{name}: {source} missing in the archive")
            shutil.copytree(source_dir, version_dir / target)

        if force:
            for old in installed_versions(component_dir):
                if old != version_dir:
                    shutil.rmtree(old)
    log(f"{name}: installed {version_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        default=Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "lutris/runtime",
    )
    parser.add_argument("--force", action="store_true", help="reinstall even if a component exists")
    args = parser.parse_args()
    args.runtime_dir.mkdir(parents=True, exist_ok=True)

    failed = 0
    for component in COMPONENTS:
        try:
            install_component(component, args.runtime_dir, args.force)
        except (OSError, RuntimeError, ValueError, tarfile.TarError) as error:
            print(f"[lutris-runtime] {component['name']}: {error}", file=sys.stderr, flush=True)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
