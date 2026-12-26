#!/usr/bin/env python3

import argparse
import hashlib
import http.client
import json
import os
import shutil
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
from pathlib import Path
from urllib.parse import urlsplit, unquote


UPSTREAM_HOST = os.environ.get("SWG_PROXY_UPSTREAM_HOST", "updater.swginfinity.com")
UPSTREAM_HOSTS = {
    UPSTREAM_HOST,
    "api2.swginfinity.com",
    "repo.steampowered.com",
}
ALLOWED_DOWNLOAD_HOSTS = UPSTREAM_HOSTS | {"cdn.swginfinity.com"}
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
        self.connection.settimeout(60)
        try:
            request_line = self.rfile.readline().decode("ascii", errors="replace").strip()
        except (OSError, ValueError):
            return
        if not request_line:
            return
        if not request_line.startswith("CONNECT "):
            self._respond(405, b"Method Not Allowed")
            return

        target = request_line.split()[1]
        parsed = urlsplit(f"//{target}")
        if parsed.hostname not in UPSTREAM_HOSTS or parsed.port not in {None, 443}:
            self._respond(403, b"Forbidden")
            return

        while True:
            try:
                line = self.rfile.readline()
            except (OSError, ValueError):
                return
            if line in {b"\r\n", b"\n", b""}:
                break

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
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError, socket.timeout):
            pass

    def _handle_https_request(self, host: str) -> None:
        try:
            request_line = self.rfile.readline().decode("ascii", errors="replace").strip()
        except (OSError, ValueError):
            return
        if not request_line:
            return
        parts = request_line.split(" ", 2)
        if len(parts) != 3:
            self._respond(400, b"Bad Request")
            return
        method, path, _ = parts
        print(f"{method} {path}", file=sys.stderr, flush=True)
        headers = {}
        while True:
            try:
                line = self.rfile.readline()
            except (OSError, ValueError):
                return
            if line in {b"\r\n", b"\n", b""}:
                break
            if b":" not in line:
                self._respond(400, b"Bad Request")
                return
            name, value = line.decode("latin-1").split(":", 1)
            headers[name.lower()] = value.strip()
        body = b""
        if content_length := headers.get("content-length"):
            try:
                body = self.rfile.read(int(content_length))
            except (OSError, ValueError):
                return

        raw_path = path
        parsed_path = urlsplit(path)
        path = unquote(parsed_path.path)
        if parsed_path.query:
            path = path + "?" + parsed_path.query

        if host == UPSTREAM_HOST and method in {"GET", "HEAD"} and path.split("?")[0] in {f"/{name}" for name in MANIFESTS.values()}:
            self._serve_manifest(path.split("?")[0].removeprefix("/"), method == "HEAD")
            return
        if host == UPSTREAM_HOST and method in {"GET", "HEAD"} and path.split("?")[0].startswith("/files/"):
            branch, _, name = path.split("?")[0].removeprefix("/files/").partition("/")
            if branch in MANIFESTS and name:
                self._serve_game_file(branch, name, headers, method == "HEAD")
                return

        self._proxy_request(host, method, path, headers, body)

    def _serve_manifest(self, name: str, head: bool = False) -> None:
        manifest_path = self.server.cache / name
        manifest_age = time.time() - manifest_path.stat().st_mtime if manifest_path.is_file() else None
        if manifest_age is None or manifest_age >= 60:
            lock = self.server.download_lock(name)
            with lock:
                try:
                    temporary = manifest_path.with_name(f"{manifest_path.name}.part")
                    subprocess.run(
                        [
                            "curl",
                            "--fail",
                            "--location",
                            "--silent",
                            "--show-error",
                            "--retry",
                            "3",
                            "--connect-timeout",
                            "20",
                            "--speed-limit",
                            "1024",
                            "--speed-time",
                            "30",
                            "--proto",
                            "=https",
                            "--output",
                            str(temporary),
                            f"https://{UPSTREAM_HOST}/{name}",
                        ],
                        check=True,
                        env=direct_environment(),
                    )
                    temporary.replace(manifest_path)
                except subprocess.CalledProcessError:
                    temporary.unlink(missing_ok=True)
                    if not manifest_path.is_file():
                        print("manifest fetch failed", file=sys.stderr, flush=True)
                        self._respond(502, b"Manifest unavailable")
                        return
        print(f"manifest served ({manifest_path.stat().st_size} bytes)", file=sys.stderr, flush=True)
        if head:
            self._respond_head(manifest_path.stat().st_size)
            return
        self._respond(200, manifest_path.read_bytes(), "application/json")

    def _serve_game_file(self, branch: str, name: str, headers: dict[str, str], head: bool = False) -> None:
        try:
            destination = self.server.safe_destination(name, branch)
        except (RuntimeError, ValueError):
            self._respond(400, b"Bad Request")
            return
        try:
            manifest = self.server.load_manifest(branch)
        except (RuntimeError, json.JSONDecodeError, KeyError):
            self._respond(502, b"Manifest unavailable")
            return
        entry = next((item for item in manifest.get("required", []) if item["name"] == name), None)
        if entry is None:
            self._respond(404, b"Unknown game file")
            return

        url = entry.get("url", "")
        try:
            parsed_url = urlsplit(url)
        except ValueError:
            self._respond(502, b"Invalid download URL")
            return
        if parsed_url.scheme != "https" or parsed_url.hostname not in ALLOWED_DOWNLOAD_HOSTS:
            self._respond(502, b"Disallowed download URL")
            return

        expected_md5 = entry["md5"].lower()
        expected_size = int(entry.get("size", 0))

        # Cache hit: serve immediately without downloading.
        if destination.is_file() and self.server.md5sum(destination) == expected_md5:
            if head:
                self._respond_head(destination.stat().st_size)
                return
            self._respond_file(destination, headers)
            return

        # Local copy: if the same file (matching checksum) already exists in a
        # sibling branch's cache (e.g. live <-> tc), copy it locally instead of
        # downloading it again. This saves bandwidth and time when switching
        # between the Live and Test Center branches.
        sibling_copied = False
        for other_branch in MANIFESTS:
            if other_branch == branch:
                continue
            try:
                other_destination = self.server.safe_destination(name, other_branch)
            except (RuntimeError, ValueError):
                continue
            if not other_destination.is_file():
                continue
            try:
                if self.server.md5sum(other_destination) != expected_md5:
                    continue
            except OSError:
                continue
            try:
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists() or destination.is_symlink():
                    destination.unlink()
                try:
                    os.link(other_destination, destination)
                except OSError:
                    shutil.copyfile(other_destination, destination)
                sibling_copied = True
                break
            except OSError:
                continue

        if sibling_copied:
            if head:
                self._respond_head(destination.stat().st_size)
                return
            self._respond_file(destination, headers)
            return

        # Cache miss: stream from upstream to the client while writing to cache.
        # Send headers immediately so the client does not time out on large files.
        # Honour Range requests so paused downloads can be resumed instead of
        # restarting from the beginning.
        temporary = destination.with_name(f"{destination.name}.part")
        temporary.parent.mkdir(parents=True, exist_ok=True)

        # Parse the requested byte range (if any).
        status = 200
        start = 0
        end = expected_size - 1 if expected_size and expected_size > 0 else None
        range_header = headers.get("range", "")
        if range_header.startswith("bytes=") and "," not in range_header:
            first, _, last = range_header.removeprefix("bytes=").partition("-")
            try:
                if first:
                    start = int(first)
                    if last:
                        end = int(last)
                    elif expected_size and expected_size > 0:
                        end = expected_size - 1
                elif last and expected_size and expected_size > 0:
                    suffix = int(last)
                    start = max(expected_size - suffix, 0)
                    end = expected_size - 1
                if expected_size and expected_size > 0:
                    start = max(0, min(start, expected_size - 1))
                    if end is None:
                        end = expected_size - 1
                    end = max(start, min(end, expected_size - 1))
                if start > 0 or (range_header and end is not None and end < (expected_size - 1 if expected_size else 0)):
                    status = 206
            except ValueError:
                start, end = 0, (expected_size - 1 if expected_size and expected_size > 0 else None)
                status = 200

        if end is not None and start > end:
            start, end = 0, (expected_size - 1 if expected_size and expected_size > 0 else None)
            status = 200

        # Send headers immediately.
        if status == 206 and end is not None:
            length = end - start + 1
            head_block = (
                "HTTP/1.1 206 Partial Content\r\n"
                "Content-Type: application/octet-stream\r\n"
                f"Content-Length: {length}\r\n"
                f"Content-Range: bytes {start}-{end}/{expected_size}\r\n"
                "Accept-Ranges: bytes\r\n"
                "Connection: close\r\n\r\n"
            )
        else:
            size = expected_size if expected_size and expected_size > 0 else None
            head_block = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: application/octet-stream\r\n"
            )
            if size is not None:
                head_block += f"Content-Length: {size}\r\n"
            head_block += "Accept-Ranges: bytes\r\n"
            head_block += "Connection: close\r\n\r\n"
        self.wfile.write(head_block.encode("ascii"))
        self.wfile.flush()

        lock = self.server.download_lock(f"{branch}:{name}")
        with lock:
            # Another request may have finished the download while we waited.
            if destination.is_file() and self.server.md5sum(destination) == expected_md5:
                if not head:
                    offset = start
                    with destination.open("rb", buffering=0) as cached_file:
                        cached_file.seek(offset)
                        while True:
                            to_read = 65536
                            if end is not None:
                                to_read = min(to_read, end + 1 - offset)
                            if to_read <= 0:
                                break
                            chunk = cached_file.read(to_read)
                            if not chunk:
                                break
                            try:
                                self.wfile.write(chunk)
                                self.wfile.flush()
                            except (BrokenPipeError, ConnectionResetError, OSError):
                                break
                            offset += len(chunk)
                            if end is not None and offset > end:
                                break
                return

            # HEAD requests only need the download + cache, no body.
            if head:
                process = subprocess.Popen(
                    [
                        "curl",
                        "--fail",
                        "--location",
                        "--silent",
                        "--show-error",
                        "--connect-timeout",
                        "20",
                        "--speed-limit",
                        "1024",
                        "--speed-time",
                        "30",
                        "--proto",
                        "=https",
                        "--continue-at",
                        "-",
                        "--output",
                        str(temporary),
                        "--",
                        url,
                    ],
                    stderr=subprocess.PIPE,
                    env=direct_environment(),
                )
                process.wait()
                stderr_data = process.stderr.read()
                if process.returncode != 0:
                    print(
                        f"curl failed: {stderr_data.decode('utf-8', errors='replace').strip()}",
                        file=sys.stderr,
                        flush=True,
                    )
                    return
                digest = hashlib.md5()
                with temporary.open("rb") as verify_file:
                    for chunk in iter(lambda: verify_file.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != expected_md5:
                    temporary.unlink(missing_ok=True)
                    return
                try:
                    temporary.replace(destination)
                except OSError:
                    temporary.unlink(missing_ok=True)
                return

            process = subprocess.Popen(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--connect-timeout",
                    "20",
                    "--speed-limit",
                    "1024",
                    "--speed-time",
                    "30",
                    "--proto",
                    "=https",
                    "--continue-at",
                    "-",
                    "--output",
                    str(temporary),
                    "--",
                    url,
                ],
                stderr=subprocess.PIPE,
                env=direct_environment(),
            )

            offset = start
            aborted = False
            file_handle = None
            try:
                while True:
                    if end is not None and offset > end:
                        break
                    if file_handle is None:
                        if temporary.exists():
                            file_handle = temporary.open("rb", buffering=0)
                            file_handle.seek(offset)
                        else:
                            if process.poll() is not None:
                                break
                            time.sleep(0.05)
                            continue
                    to_read = 65536
                    if end is not None:
                        to_read = min(to_read, end + 1 - offset)
                    if to_read <= 0:
                        break
                    chunk = file_handle.read(to_read)
                    if chunk:
                        try:
                            self.wfile.write(chunk)
                            self.wfile.flush()
                        except (BrokenPipeError, ConnectionResetError, OSError):
                            aborted = True
                            break
                        offset += len(chunk)
                    else:
                        if process.poll() is not None:
                            break
                        time.sleep(0.02)
            finally:
                if file_handle is not None:
                    try:
                        file_handle.close()
                    except OSError:
                        pass

            if aborted:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
                process.wait()
                return

            process.wait()
            stderr_data = process.stderr.read()
            if process.returncode != 0:
                print(
                    f"curl failed: {stderr_data.decode('utf-8', errors='replace').strip()}",
                    file=sys.stderr,
                    flush=True,
                )
                return

            digest = hashlib.md5()
            with temporary.open("rb") as verify_file:
                for chunk in iter(lambda: verify_file.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected_md5:
                temporary.unlink(missing_ok=True)
                return

            try:
                temporary.replace(destination)
            except OSError:
                temporary.unlink(missing_ok=True)
                return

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
            if key not in {"connection", "host", "proxy-connection", "content-length"}
        }
        if body:
            request_headers["content-length"] = str(len(body))

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                return None

        opener = urllib.request.build_opener(NoRedirect)
        try:
            request = urllib.request.Request(
                f"https://{host}{path}",
                data=body or None,
                headers=request_headers,
                method=method,
            )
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
            hop_by_hop = {
                "connection", "keep-alive", "proxy-authenticate",
                "proxy-authorization", "te", "trailers",
                "transfer-encoding", "upgrade",
            }
            for key, value in response.headers.items():
                if key.lower() in hop_by_hop:
                    continue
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

    def _respond_head(self, size: int) -> None:
        self.wfile.write(
            (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: application/octet-stream\r\n"
                f"Content-Length: {size}\r\n"
                "Accept-Ranges: bytes\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
        )
        self.wfile.flush()

    def _respond_streaming_start(self, size: int | None) -> None:
        """Send 200 OK headers immediately, before the body is ready."""
        head = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: application/octet-stream\r\n"
        )
        if size is not None:
            head += f"Content-Length: {size}\r\n"
        head += "Accept-Ranges: bytes\r\n"
        head += "Connection: close\r\n\r\n"
        self.wfile.write(head.encode("ascii"))
        self.wfile.flush()

    def _stream_file(self, path: Path) -> None:
        """Stream a file's contents to the client in chunks."""
        try:
            with path.open("rb") as file:
                while chunk := file.read(256 * 1024):
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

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
                    end = size - 1
                else:
                    start, end = 0, size - 1
            except ValueError:
                start, end = 0, size - 1
            start = max(start, 0)
            end = min(end, size - 1)
            if size == 0 or start > end or start >= size:
                self.wfile.write(
                    (
                        "HTTP/1.1 416 Range Not Satisfiable\r\n"
                        "Content-Type: application/octet-stream\r\n"
                        f"Content-Range: bytes */{size}\r\n"
                        "Content-Length: 0\r\n"
                        "Connection: close\r\n\r\n"
                    ).encode("ascii")
                )
                self.wfile.flush()
                return
            status = 206
        length = end - start + 1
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

    def safe_destination(self, name: str, branch: str = "live") -> Path:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"Unsafe manifest path: {name}")
        destination = self.target / branch / relative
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
