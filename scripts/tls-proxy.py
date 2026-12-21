#!/usr/bin/env python3

import argparse
import hashlib
import http.client
import json
import os
import socketserver
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
from pathlib import Path
from urllib.parse import urlsplit


UPSTREAM_HOST = "updater.swginfinity.com"
UPSTREAM_HOSTS = {
    UPSTREAM_HOST,
    "api2.swginfinity.com",
    "repo.steampowered.com",
}
MANIFESTS = {
    "live": "manifest.json",
    "tc": "manifest-tc.json",
}


def direct_environment() -> dict[str, str]:
    environment = os.environ.copy()
    for name in (
        "ALL_PROXY",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "all_proxy",
        "http_proxy",
        "https_proxy",
        "CURL_CA_BUNDLE",
        "SSL_CERT_FILE",
        "REQUESTS_CA_BUNDLE",
    ):
        environment.pop(name, None)
    return environment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--certificate", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    return parser.parse_args()


class ProxyHandler(socketserver.StreamRequestHandler):
    server: "ProxyServer"

    def handle(self) -> None:
        request_line = self.rfile.readline().decode("ascii", errors="replace").strip()
        if not request_line.startswith("CONNECT "):
            self._respond(405, b"Method Not Allowed")
            return

        target = request_line.split()[1]
        parsed = urlsplit(f"//{target}")
        if parsed.hostname not in UPSTREAM_HOSTS or parsed.port not in {None, 443}:
            self._respond(403, b"Forbidden")
            return

        while self.rfile.readline() not in {b"\r\n", b"\n", b""}:
            pass

        self.wfile.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        self.wfile.flush()
        self.connection = self.server.context.wrap_socket(
            self.connection,
            server_side=True,
        )
        self.rfile = self.connection.makefile("rb", buffering=0)
        self.wfile = self.connection.makefile("wb", buffering=0)

        try:
            self._handle_https_request(parsed.hostname)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
            pass

    def _handle_https_request(self, host: str) -> None:
        request_line = self.rfile.readline().decode("ascii", errors="replace").strip()
        if not request_line:
            return
        method, path, _ = request_line.split(" ", 2)
        print(f"{method} {path}", file=sys.stderr, flush=True)
        headers = {}
        while True:
            line = self.rfile.readline()
            if line in {b"\r\n", b"\n", b""}:
                break
            name, value = line.decode("latin-1").split(":", 1)
            headers[name.lower()] = value.strip()
        body = b""
        if content_length := headers.get("content-length"):
            body = self.rfile.read(int(content_length))

        if host == UPSTREAM_HOST and method == "GET" and path in {f"/{name}" for name in MANIFESTS.values()}:
            self._serve_manifest(path.removeprefix("/"))
            return
        if host == UPSTREAM_HOST and method == "GET" and path.startswith("/files/"):
            branch, _, name = path.removeprefix("/files/").partition("/")
            if branch in MANIFESTS and name:
                self._serve_game_file(branch, name, headers)
                return

        self._proxy_request(host, method, path, headers, body)

    def _serve_manifest(self, name: str) -> None:
        manifest_path = self.server.cache / name
        manifest_age = time.time() - manifest_path.stat().st_mtime if manifest_path.is_file() else None
        if manifest_age is None or manifest_age >= 60:
            try:
                subprocess.run(
                    [
                        "curl",
                        "--fail",
                        "--location",
                        "--silent",
                        "--show-error",
                        "--retry",
                        "3",
                        "--output",
                        str(manifest_path),
                        f"https://{UPSTREAM_HOST}/{name}",
                    ],
                    check=True,
                    env=direct_environment(),
                )
            except subprocess.CalledProcessError:
                if not manifest_path.is_file():
                    print("manifest fetch failed", file=sys.stderr, flush=True)
                    self._respond(502, b"Manifest unavailable")
                    return
        print(f"manifest served ({manifest_path.stat().st_size} bytes)", file=sys.stderr, flush=True)
        self._respond(200, manifest_path.read_bytes(), "application/json")

    def _serve_game_file(self, branch: str, name: str, headers: dict[str, str]) -> None:
        destination = self.server.safe_destination(name)
        try:
            manifest = self.server.load_manifest(branch)
        except RuntimeError:
            self._respond(502, b"Manifest unavailable")
            return
        entry = next((item for item in manifest.get("required", []) if item["name"] == name), None)
        if entry is None:
            self._respond(404, b"Unknown game file")
            return

        expected_md5 = entry["md5"].lower()
        with self.server.download_lock(name):
            if not destination.is_file() or self.server.md5sum(destination) != expected_md5:
                temporary = destination.with_name(f"{destination.name}.part")
                try:
                    temporary.parent.mkdir(parents=True, exist_ok=True)
                    subprocess.run(
                        [
                            "curl",
                            "--fail",
                            "--location",
                            "--silent",
                            "--show-error",
                            "--retry",
                            "5",
                            "--retry-all-errors",
                            "--continue-at",
                            "-",
                            "--output",
                            str(temporary),
                            entry["url"],
                        ],
                        check=True,
                        env=direct_environment(),
                    )
                    if self.server.md5sum(temporary) != expected_md5:
                        temporary.unlink(missing_ok=True)
                        self._respond(502, b"Game file checksum mismatch")
                        return
                    temporary.replace(destination)
                except subprocess.CalledProcessError:
                    self._respond(502, b"Game file unavailable")
                    return

            if self.server.md5sum(destination) != expected_md5:
                self._respond(502, b"Game file checksum mismatch")
                return

        self._respond_file(destination, headers)

    def _proxy_request(
        self,
        host: str,
        method: str,
        path: str,
        headers: dict[str, str],
        body: bytes,
    ) -> None:
        request_headers = {
            key: value
            for key, value in headers.items()
            if key not in {"connection", "host", "proxy-connection"}
        }
        request = urllib.request.Request(
            f"https://{host}{path}",
            data=body or None,
            headers=request_headers,
            method=method,
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            response = opener.open(request, timeout=30)
        except urllib.error.HTTPError as error:
            response = error
        except urllib.error.URLError:
            self._respond(502, b"Upstream unavailable")
            return

        try:
            status = response.status
            reason = http.client.responses.get(status, "Upstream Response")
            self.wfile.write(f"HTTP/1.1 {status} {reason}\r\n".encode("ascii"))
            for key in (
                "Content-Type",
                "Content-Length",
                "Content-Encoding",
                "Content-Range",
                "Accept-Ranges",
                "ETag",
                "Last-Modified",
                "Cache-Control",
            ):
                if (value := response.headers.get(key)) is not None:
                    self.wfile.write(f"{key}: {value}\r\n".encode("latin-1"))
            self.wfile.write(b"Connection: close\r\n\r\n")
            self.wfile.flush()
            while chunk := response.read(256 * 1024):
                self.wfile.write(chunk)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError, http.client.HTTPException):
            pass
        finally:
            response.close()

    def _respond(
        self,
        status: int,
        content: bytes,
        content_type: str = "text/plain",
    ) -> None:
        reason = http.client.responses.get(status, "Error")
        self.wfile.write(
            (
                f"HTTP/1.1 {status} {reason}\r\n"
                f"Content-Type: {content_type}\r\n"
                f"Content-Length: {len(content)}\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
        )
        self.wfile.write(content)
        self.wfile.flush()

    def _respond_file(self, path: Path, headers: dict[str, str]) -> None:
        size = path.stat().st_size
        start, end = 0, size - 1
        status = 200
        range_header = headers.get("range", "")
        if range_header.startswith("bytes=") and "," not in range_header:
            first, _, last = range_header.removeprefix("bytes=").partition("-")
            try:
                if first:
                    start = int(first)
                    end = int(last) if last else size - 1
                elif last:
                    start = max(size - int(last), 0)
            except ValueError:
                start, end = 0, size - 1
            start = max(start, 0)
            end = min(end, size - 1)
            if start > end:
                self._respond(416, b"Range Not Satisfiable")
                return
            status = 206 if (start, end) != (0, size - 1) else 200
        length = end - start + 1 if status == 206 else size
        head = (
            f"HTTP/1.1 {status} {http.client.responses[status]}\r\n"
            "Content-Type: application/octet-stream\r\n"
            f"Content-Length: {length}\r\n"
            "Accept-Ranges: bytes\r\n"
        )
        if status == 206:
            head += f"Content-Range: bytes {start}-{end}/{size}\r\n"
        head += "Connection: close\r\n\r\n"
        self.wfile.write(head.encode("ascii"))
        remaining = length
        with path.open("rb") as file:
            file.seek(start)
            while remaining > 0:
                chunk = file.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)
        self.wfile.flush()


class ProxyServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        handler: type[ProxyHandler],
        context: ssl.SSLContext,
        target: Path,
        cache: Path,
    ) -> None:
        super().__init__(address, handler)
        self.context = context
        self.target = target
        self.cache = cache
        self._download_locks: dict[str, threading.Lock] = {}
        self._download_locks_guard = threading.Lock()

    def download_lock(self, name: str) -> threading.Lock:
        with self._download_locks_guard:
            return self._download_locks.setdefault(name, threading.Lock())

    def load_manifest(self, branch: str) -> dict:
        manifest_path = self.cache / MANIFESTS[branch]
        if not manifest_path.is_file():
            raise RuntimeError("Manifest unavailable")
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    def safe_destination(self, name: str) -> Path:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"Unsafe manifest path: {name}")
        destination = self.target / relative
        if self.target.resolve() not in destination.resolve().parents:
            raise RuntimeError(f"Unsafe manifest path: {name}")
        return destination

    @staticmethod
    def md5sum(path: Path) -> str:
        digest = hashlib.md5()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()


def sanitize_environment() -> None:
    """Never trust the local proxy CA for upstream connections.

    The CA is only meant for the Wine prefix. If one of these variables
    points at it, the proxy would accept forged upstream certificates.
    """
    for name in ("SSL_CERT_FILE", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE"):
        os.environ.pop(name, None)


def main() -> None:
    sanitize_environment()
    args = parse_args()
    args.target.mkdir(parents=True, exist_ok=True)
    args.cache.mkdir(parents=True, exist_ok=True)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(args.certificate, args.key)
    context.set_alpn_protocols(["http/1.1"])

    with ProxyServer(
        ("127.0.0.1", args.port),
        ProxyHandler,
        context,
        args.target,
        args.cache,
    ) as server:
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
