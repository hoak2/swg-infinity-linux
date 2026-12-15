#!/usr/bin/env python3
"""Add (or update) a non-Steam shortcut in every Steam user's shortcuts.vdf."""

import argparse
import shutil
import struct
import sys
import time
import zlib
from pathlib import Path

STEAM_ROOTS = (
    Path.home() / ".local/share/Steam",
    Path.home() / ".steam/steam",
    Path.home() / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--exe", required=True)
    parser.add_argument("--start-dir", required=True)
    parser.add_argument("--launch-options", default="start")
    parser.add_argument("--icon", default="")
    parser.add_argument("--remove", action="store_true", help="Verknüpfung entfernen")
    return parser.parse_args()


def read_cstring(data: bytes, pos: int) -> tuple[str, int]:
    end = data.index(b"\x00", pos)
    return data[pos:end].decode("utf-8", "replace"), end + 1


def parse_object(data: bytes, pos: int) -> tuple[dict, int]:
    result: dict = {}
    while True:
        kind = data[pos]
        pos += 1
        if kind == 0x08:
            return result, pos
        key, pos = read_cstring(data, pos)
        if kind == 0x00:
            result[key], pos = parse_object(data, pos)
        elif kind == 0x01:
            result[key], pos = read_cstring(data, pos)
        elif kind == 0x02:
            result[key] = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        else:
            raise ValueError(f"Unbekannter VDF-Typ {kind:#x}")


def write_object(obj: dict) -> bytes:
    out = bytearray()
    for key, value in obj.items():
        name = key.encode("utf-8") + b"\x00"
        if isinstance(value, dict):
            out += b"\x00" + name + write_object(value)
        elif isinstance(value, int):
            out += b"\x02" + name + struct.pack("<i", value)
        else:
            out += b"\x01" + name + str(value).encode("utf-8") + b"\x00"
    out += b"\x08"
    return bytes(out)


def load(path: Path) -> dict:
    if not path.exists():
        return {"shortcuts": {}}
    data = path.read_bytes()
    if not data.startswith(b"\x00"):
        raise ValueError("shortcuts.vdf hat ein unerwartetes Format")
    root, _ = parse_object(data, 0)
    root.setdefault("shortcuts", {})
    return root


def app_id(exe: str, name: str) -> int:
    value = zlib.crc32((exe + name).encode("utf-8")) | 0x80000000
    return struct.unpack("<i", struct.pack("<I", value))[0]


def find_userdirs() -> list[Path]:
    userdirs: list[Path] = []
    for root in STEAM_ROOTS:
        base = root / "userdata"
        if base.is_dir():
            userdirs += [p for p in base.iterdir() if p.name.isdigit() and p.name != "0"]
    seen: set[Path] = set()
    return [p for p in userdirs if not (p.resolve() in seen or seen.add(p.resolve()))]


def remove_shortcut(name: str) -> None:
    for userdir in find_userdirs():
        path = userdir / "config" / "shortcuts.vdf"
        if not path.exists():
            continue
        root = load(path)
        remaining = [v for v in root["shortcuts"].values() if v.get("AppName") != name]
        if len(remaining) == len(root["shortcuts"]):
            continue
        shutil.copy2(path, path.with_name(f"shortcuts.vdf.bak-{int(time.time())}"))
        root["shortcuts"] = {str(i): v for i, v in enumerate(remaining)}
        path.write_bytes(write_object(root))
        print(f"Steam-Verknüpfung entfernt: {path}")


def main() -> None:
    args = parse_args()
    if args.remove:
        remove_shortcut(args.name)
        return
    exe = f'"{args.exe}"'
    entry = {
        "appid": app_id(exe, args.name),
        "AppName": args.name,
        "Exe": exe,
        "StartDir": f'"{args.start_dir}"',
        "icon": args.icon,
        "ShortcutPath": "",
        "LaunchOptions": args.launch_options,
        "IsHidden": 0,
        "AllowDesktopConfig": 1,
        "AllowOverlay": 1,
        "OpenVR": 0,
        "Devkit": 0,
        "DevkitGameID": "",
        "DevkitOverrideAppID": 0,
        "LastPlayTime": 0,
        "FlatpakAppID": "",
        "tags": {},
    }

    userdirs = find_userdirs()
    if not userdirs:
        sys.exit("Kein Steam-Benutzerverzeichnis gefunden. Steam einmal starten und anmelden.")

    for userdir in userdirs:
        path = userdir / "config" / "shortcuts.vdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        root = load(path)
        shortcuts = root["shortcuts"]
        existing = next((k for k, v in shortcuts.items() if v.get("AppName") == args.name), None)
        if existing is not None:
            entry["tags"] = shortcuts[existing].get("tags", {})
            shortcuts[existing] = entry
        else:
            shortcuts[str(len(shortcuts))] = entry
        if path.exists():
            shutil.copy2(path, path.with_name(f"shortcuts.vdf.bak-{int(time.time())}"))
        path.write_bytes(write_object(root))
        print(f"Steam-Verknüpfung eingetragen: {path}")


if __name__ == "__main__":
    main()
