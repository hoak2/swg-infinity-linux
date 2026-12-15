#!/usr/bin/env python3
"""Set the Wine DPI (LogPixels) of a prefix. 96 DPI equals a scale of 1.0."""

import re
import sys
from pathlib import Path


def set_log_pixels(path: Path, section_pattern: str, value: int) -> bool:
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    section = re.search(
        rf"^\[{section_pattern}\][^\n]*\n(?:(?!\[)[^\n]*\n)*", text, re.MULTILINE
    )
    entry = f'"LogPixels"=dword:{value:08x}'
    if section:
        body = section.group(0)
        if re.search(r'^"LogPixels"=', body, re.MULTILINE):
            new_body = re.sub(r'^"LogPixels"=.*$', entry, body, flags=re.MULTILINE)
        else:
            new_body = body.rstrip("\n") + "\n" + entry + "\n"
    else:
        return False
    path.write_text(text.replace(body, new_body, 1), encoding="utf-8", errors="surrogateescape")
    return True


def main() -> None:
    prefix = Path(sys.argv[1])
    scale = float(sys.argv[2])
    value = max(96, min(480, round(96 * scale)))

    targets = (
        (
            prefix / "user.reg",
            r"Software\\\\Wine\\\\Fonts",
        ),
        (
            prefix / "system.reg",
            r"System\\\\ControlSet001\\\\Hardware Profiles\\\\Current\\\\Software\\\\Fonts",
        ),
    )
    for path, pattern in targets:
        if path.is_file():
            set_log_pixels(path, pattern, value)
    print(f"Wine-DPI auf {value} gesetzt (Skalierung {scale}).")


if __name__ == "__main__":
    main()
