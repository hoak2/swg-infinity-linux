#!/usr/bin/env python3

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse


DEFAULT_MANIFEST_URL = "https://updater.swginfinity.com/manifest.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--manifest-url", default=DEFAULT_MANIFEST_URL)
    parser.add_argument("target", type=Path)
    parser.add_argument("cache", type=Path)
    return parser.parse_args()


def download(url: str, destination: Path, resume: bool = True) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f"{destination.name}.part")

    def run(resume_transfer: bool) -> None:
        command = [
            "curl",
            "--fail",
            "--location",
            "--retry",
            "5",
            "--retry-all-errors",
            "--connect-timeout",
            "20",
            "--output",
            str(temporary),
        ]
        if resume_transfer:
            command += ["--continue-at", "-"]
        subprocess.run(command + [url], check=True)

    try:
        run(resume)
    except subprocess.CalledProcessError:
        if not resume:
            raise
        # A stale or already complete .part file makes curl fail with a range
        # error on every later run: start over once, without resuming.
        temporary.unlink(missing_ok=True)
        try:
            run(False)
        except subprocess.CalledProcessError:
            temporary.unlink(missing_ok=True)
            raise
    temporary.replace(destination)


def megabytes(size: int) -> str:
    return f"{size / 1_000_000:.1f} MB"


def md5sum(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_destination(root: Path, name: str) -> Path:
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise SystemExit(f"Unsafe manifest path: {name}")
    destination = root / relative
    if root.resolve() not in destination.resolve().parents:
        raise SystemExit(f"Unsafe manifest path: {name}")
    return destination


def main() -> None:
    args = parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    manifest_path = args.cache / "manifest.json"
    try:
        download(args.manifest_url, manifest_path, resume=False)
    except subprocess.CalledProcessError:
        if not manifest_path.is_file():
            raise
        print(
            "Warning: could not refresh the manifest; using the cached copy.",
            file=sys.stderr,
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest["required"]
    except (KeyError, json.JSONDecodeError) as error:
        raise SystemExit(f"Invalid SWG manifest: {error}") from error

    args.target.mkdir(parents=True, exist_ok=True)
    total = sum(int(entry["size"]) for entry in entries)
    downloaded = 0

    for index, entry in enumerate(entries, 1):
        name = entry["name"]
        expected_md5 = entry["md5"].lower()
        url = entry["url"]
        if urlparse(url).scheme not in {"http", "https"}:
            raise SystemExit(f"Invalid download URL: {url}")

        destination = safe_destination(args.target, name)
        if destination.is_file() and md5sum(destination) == expected_md5:
            print(f"[{index}/{len(entries)}] Already up to date: {name}")
            downloaded += int(entry["size"])
            continue

        if args.check_only:
            raise SystemExit(f"SWG Live is out of date: {name}")

        print(f"[{index}/{len(entries)}] Downloading: {name}")
        download(url, destination)
        actual_md5 = md5sum(destination)
        if actual_md5 != expected_md5:
            destination.unlink(missing_ok=True)
            raise SystemExit(
                f"MD5 verification failed for {name}: "
                f"expected {expected_md5}, got {actual_md5}"
            )
        downloaded += int(entry["size"])
        percent = round(100 * downloaded / total) if total else 100
        print(f"  verified – Total {percent} % ({megabytes(downloaded)} of {megabytes(total)})")

    files = "file" if len(entries) == 1 else "files"
    if args.check_only:
        print(f"SWG Live fully verified: {len(entries)} {files}.")
    else:
        print(f"SWG Live fully synchronized: {len(entries)} {files}.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print(f"Download failed (exit code {error.returncode}).", file=sys.stderr)
        raise SystemExit(error.returncode) from error
