#!/usr/bin/env python3

import argparse
import sqlite3
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("source_config", type=Path)
    parser.add_argument("config_dir", type=Path)
    parser.add_argument("slug")
    parser.add_argument("prefix", type=Path)
    parser.add_argument("webview_dir", type=Path)
    parser.add_argument("scale", nargs="?", default="")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.database.is_file():
        raise SystemExit(f"Lutris-Datenbank fehlt: {args.database}")
    if not args.source_config.is_file():
        raise SystemExit(f"Lutris-Konfiguration fehlt: {args.source_config}")

    connection = sqlite3.connect(args.database)
    try:
        row = connection.execute(
            "SELECT id, configpath FROM games WHERE slug = ? LIMIT 1",
            (args.slug,),
        ).fetchone()

        if row:
            game_id, config_path = row
            if not config_path:
                config_path = f"{args.slug}-lutris-{int(time.time())}"
            connection.execute(
                """
                UPDATE games
                SET name = ?, sortname = ?, installer_slug = ?, platform = ?,
                    runner = ?, executable = ?, directory = ?, updated = CURRENT_TIMESTAMP,
                    installed = 1, configpath = ?
                WHERE id = ?
                """,
                (
                    "SWG Infinity",
                    "SWG Infinity",
                    "swg-infinity-lutris",
                    "Windows",
                    "wine",
                    str(args.prefix / "drive_c/SWGInfinity/infinity-launcher.exe"),
                    str(args.prefix),
                    config_path,
                    game_id,
                ),
            )
        else:
            config_path = f"{args.slug}-lutris-{int(time.time())}"
            connection.execute(
                """
                INSERT INTO games (
                    name, sortname, slug, installer_slug, platform, runner,
                    executable, directory, updated, installed, installed_at, configpath
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 1, ?, ?)
                """,
                (
                    "SWG Infinity",
                    "SWG Infinity",
                    args.slug,
                    "swg-infinity-lutris",
                    "Windows",
                    "wine",
                    str(args.prefix / "drive_c/SWGInfinity/infinity-launcher.exe"),
                    str(args.prefix),
                    int(time.time()),
                    config_path,
                ),
            )
        connection.commit()
    finally:
        connection.close()

    args.config_dir.mkdir(parents=True, exist_ok=True)
    windows_webview_dir = "Z:" + str(args.webview_dir).replace("/", "\\")
    config = args.source_config.read_text(encoding="utf-8")
    config = config.replace("$GAMEDIR", str(args.prefix))
    config = config.replace("$SWG_WEBVIEW2_DIR", windows_webview_dir)
    extra_args = f" --force-device-scale-factor={args.scale}" if args.scale else ""
    config = config.replace("$SWG_WEBVIEW2_EXTRA_ARGS", extra_args)
    (args.config_dir / f"{config_path}.yml").write_text(config, encoding="utf-8")


if __name__ == "__main__":
    main()
