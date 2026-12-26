#!/usr/bin/env python3
"""Check documentation consistency.

Verifies relative Markdown links and anchors, that every CLI command from the
usage text is documented in both READMEs, that every Makefile target is listed
and that no documentation image is unused.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = [
    "README.md",
    "README.de.md",
    "SECURITY.md",
    "SECURITY.de.md",
    "TROUBLESHOOTING.md",
    "TROUBLESHOOTING.de.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "docs/TESTPLAN.md",
    "docs/TESTPLAN.de.md",
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#+)\s+(.*)$")
USAGE_CMD_RE = re.compile(r"^  ([a-z][a-z0-9-]*)\s")


def slug(text: str) -> str:
    """Approximate GitHub's heading anchor slugger."""
    text = text.strip().lower()
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "").replace("*", "")
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    seen: dict[str, int] = {}
    result: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        base = slug(match.group(2))
        count = seen.get(base, 0)
        seen[base] = count + 1
        result.add(base if count == 0 else f"{base}-{count}")
    return result


def check_links(errors: list[str]) -> None:
    anchor_cache: dict[Path, set[str]] = {}
    for name in DOCS:
        doc = ROOT / name
        if not doc.is_file():
            errors.append(f"{name}: missing document")
            continue
        text = doc.read_text(encoding="utf-8")
        for raw in LINK_RE.findall(text):
            target = raw.strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            target = target.split(" ", 1)[0].strip("<>")
            path_part, _, anchor = target.partition("#")
            path_part = path_part.split("?", 1)[0]
            if path_part:
                dest = (doc.parent / path_part).resolve()
                if not dest.exists():
                    errors.append(f"{name}: broken link '{raw}'")
                    continue
            else:
                dest = doc.resolve()
            if anchor and dest.suffix == ".md" and dest.is_file():
                if dest not in anchor_cache:
                    anchor_cache[dest] = anchors(dest)
                if anchor not in anchor_cache[dest]:
                    errors.append(f"{name}: broken anchor '{raw}'")


def check_cli_parity(errors: list[str]) -> None:
    script = (ROOT / "bin/swg-infinity").read_text(encoding="utf-8")
    usage = script.split("usage() {", 1)[1]
    body = usage.split("<<'EOF'", 1)[1].split("\nEOF", 1)[0]
    commands = [m.group(1) for line in body.splitlines() if (m := USAGE_CMD_RE.match(line))]
    commands = [cmd for cmd in commands if cmd != "help"]
    readmes = {name: (ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "README.de.md")}
    for cmd in commands:
        needle = f"`./bin/swg-infinity {cmd}`"
        for name, text in readmes.items():
            if needle not in text:
                errors.append(f"{name}: command '{cmd}' from usage() is not documented")


def check_make_targets(errors: list[str]) -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    targets: list[str] = []
    for line in makefile.splitlines():
        if line.startswith(".PHONY:"):
            targets.extend(line.split(":", 1)[1].split())
    for name in ("README.md", "README.de.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for target in targets:
            if f"`{target}`" not in text:
                errors.append(f"{name}: make target '{target}' is not documented")


def check_images(errors: list[str]) -> None:
    docs_dir = ROOT / "docs"
    if not docs_dir.is_dir():
        return
    texts: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or path.suffix.lower() == ".png":
            continue
        try:
            texts.append(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, OSError):
            continue
    combined = "\n".join(texts)
    for image in sorted(docs_dir.glob("*.png")):
        if image.name not in combined:
            errors.append(f"docs/{image.name}: image is not referenced anywhere")


def main() -> int:
    errors: list[str] = []
    check_links(errors)
    check_cli_parity(errors)
    check_make_targets(errors)
    check_images(errors)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Documentation check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
