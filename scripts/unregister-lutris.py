#!/usr/bin/env python3
"""Remove the SWG Infinity game entry and its config from Lutris."""

import argparse
import sqlite3
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("config_dir", type=Path)
    parser.add_argument("slug")
    args = parser.parse_args()

    if not args.database.is_file():
        print("Lutris-Datenbank nicht gefunden, nichts zu entfernen.")
        return

    connection = sqlite3.connect(args.database)
    try:
        rows = connection.execute(
            "SELECT id, configpath FROM games WHERE slug = ?", (args.slug,)
        ).fetchall()
        for game_id, config_path in rows:
            connection.execute("DELETE FROM games WHERE id = ?", (game_id,))
            if config_path:
                (args.config_dir / f"{config_path}.yml").unlink(missing_ok=True)
        connection.commit()
    finally:
        connection.close()
    print(f"Lutris-Einträge entfernt: {len(rows)}")


if __name__ == "__main__":
    main()
