#!/usr/bin/env python3

import argparse
import os
import stat
import sys
from pathlib import Path


RESERVED = set(' \t\n"\'\\><~|&;$*?#()`')

ENTRIES = (
    (
        "swg-infinity.desktop",
        "SWG Infinity",
        "SWG Infinity",
        "Start SWG Infinity through Lutris",
        "Startet SWG Infinity über Lutris",
        ("start",),
    ),
    (
        "swg-infinity-quick.desktop",
        "SWG Infinity (Quick Start)",
        "SWG Infinity (Schnellstart)",
        "Start SWG Infinity without the update check",
        "Startet SWG Infinity ohne Update-Prüfung",
        ("start",),
    ),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--exe",
        required=True,
        type=Path,
        help="Path to the swg-infinity command",
    )
    parser.add_argument(
        "--applications-dir",
        type=Path,
        help="Application menu directory (default: XDG data home)",
    )
    parser.add_argument(
        "--desktop",
        action="store_true",
        help="Also place the shortcuts on the desktop",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--remove", action="store_true")
    group.add_argument("--exists", action="store_true")
    return parser.parse_args()


def exec_arg(value: str) -> str:
    """Quote one Exec argument as the Desktop Entry specification requires."""
    value = value.replace("%", "%%")
    if any(character in RESERVED for character in value):
        for character in ("\\", '"', "`", "$"):
            value = value.replace(character, "\\" + character)
        value = f'"{value}"'
    return value


def exec_line(executable: Path, arguments: tuple[str, ...], quick: bool) -> str:
    command = [str(executable), *arguments]
    if quick:
        command = ["env", "SWG_SKIP_UPDATE_CHECK=1", *command]
    return " ".join(exec_arg(part) for part in command)


def entry_text(
    name: str,
    german_name: str,
    comment: str,
    german_comment: str,
    executable: Path,
    arguments: tuple[str, ...],
    quick: bool,
) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={name}\n"
        f"Name[de]={german_name}\n"
        f"Comment={comment}\n"
        f"Comment[de]={german_comment}\n"
        f"Exec={exec_line(executable, arguments, quick)}\n"
        "Icon=applications-games\n"
        "Terminal=false\n"
        "Categories=Game;\n"
        "StartupNotify=false\n"
    )


def default_applications_dir() -> Path:
    data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(data_home) if data_home else Path.home() / ".local" / "share"
    return base / "applications"


def desktop_dir() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config_home) if config_home else Path.home() / ".config"
    user_dirs = base / "user-dirs.dirs"
    if user_dirs.is_file():
        for line in user_dirs.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("XDG_DESKTOP_DIR="):
                value = line.split("=", 1)[1].strip().strip('"')
                return Path(value.replace("$HOME", str(Path.home())))
    return Path.home() / "Desktop"


def entry_paths(directory: Path) -> list[Path]:
    return [directory / entry[0] for entry in ENTRIES]


def write_entries(directory: Path, executable: Path, mode: int) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for filename, name, german_name, comment, german_comment, arguments in ENTRIES:
        path = directory / filename
        quick = filename.endswith("-quick.desktop")
        path.write_text(
            entry_text(
                name, german_name, comment, german_comment,
                executable, arguments, quick,
            ),
            encoding="utf-8",
        )
        path.chmod(mode)
        written.append(path)
    return written


def main() -> None:
    args = parse_args()
    executable = args.exe.resolve()
    if not executable.is_file():
        raise SystemExit(f"Executable is missing: {executable}")
    applications = args.applications_dir or default_applications_dir()
    directories = [applications]
    if args.desktop:
        directories.append(desktop_dir())

    if args.exists:
        paths = entry_paths(applications)
        sys.exit(0 if all(path.is_file() for path in paths) else 1)

    if args.remove:
        for directory in directories:
            for path in entry_paths(directory):
                path.unlink(missing_ok=True)
                print(f"Removed: {path}")
        return

    for directory in directories:
        mode = 0o755 if directory != applications else stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH
        for path in write_entries(directory, executable, mode):
            print(f"Created: {path}")


if __name__ == "__main__":
    main()
