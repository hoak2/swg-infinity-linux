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
        # Section missing: create it at the end of the file.
        text = text.rstrip("\n") + f"\n\n[{section_pattern}]\n{entry}\n"
        temporary = path.with_name(f"{path.name}.tmp")
        temporary.write_text(text, encoding="utf-8", errors="surrogateescape")
        temporary.replace(path)
        return True
    # Write atomically.
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text.replace(body, new_body, 1), encoding="utf-8", errors="surrogateescape")
    temporary.replace(path)
    return True


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: set-dpi.py <prefix> <scale>")
    prefix = Path(sys.argv[1])
    try:
        scale = float(sys.argv[2])
    except ValueError:
        raise SystemExit("Scale must be a number.")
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
    print(f"Wine DPI set to {value} (scale {scale}).")


if __name__ == "__main__":
    main()
