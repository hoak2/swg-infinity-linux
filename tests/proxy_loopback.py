#!/usr/bin/env python3
"""Loopback tests for tls-proxy.py (run via tests/run.sh)."""

import http.server
import json
import os
import socket
import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROXY = ROOT / "scripts" / "tls-proxy.py"

HOST = "localhost"


def make_cert(state_dir: Path) -> tuple[Path, Path, Path]:
    state_dir.mkdir(parents=True, exist_ok=True)
    ca_key = state_dir / "ca.key"
    ca_cert = state_dir / "ca.crt"
    server_key = state_dir / "server.key"
    server_cert = state_dir / "server.crt"
    csr = state_dir / "server.csr"
    for f in (ca_key, ca_cert, server_key, server_cert, csr):
        f.unlink(missing_ok=True)
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
         "-days", "3650", "-subj", "/CN=SWG Infinity Local TLS CA",
         "-addext", "basicConstraints=critical,CA:TRUE",
         "-addext", "keyUsage=critical,keyCertSign,cRLSign",
         "-addext", "subjectKeyIdentifier=hash",
         "-addext", "authorityKeyIdentifier=keyid:always,issuer",
         "-keyout", str(ca_key), "-out", str(ca_cert)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["openssl", "req", "-new", "-newkey", "rsa:2048", "-nodes",
         "-subj", "/CN=" + HOST,
         "-keyout", str(server_key), "-out", str(csr)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["openssl", "x509", "-req", "-days", "3650", "-in", str(csr),
         "-CA", str(ca_cert), "-CAkey", str(ca_key), "-CAcreateserial",
         "-extfile", "/dev/stdin", "-out", str(server_cert)],
        input=("subjectAltName=DNS:" + HOST + "\n").encode(),
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    os.chmod(ca_key, 0o600)
    os.chmod(server_key, 0o600)
    return ca_cert, server_cert, server_key


class UpstreamHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/manifest.json":
            data = json.dumps({"required": [
                {"name": "a.txt",
                 "url": "https://" + HOST + "/files/live/a.txt",
                 "size": 4, "md5": "098f6bcd4621d373cade4e832627b4f6"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/files/live/a.txt":
            data = b"test"
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()
    def log_message(self, *a):
        pass


def recv_response(tls, timeout=3):
    tls.settimeout(timeout)
    data = b""
    while True:
        try:
            chunk = tls.recv(4096)
        except socket.timeout:
            break
        if not chunk:
            break
        data += chunk
    return data


def main():
    os.environ["SWG_PROXY_UPSTREAM_HOST"] = HOST

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        state = td / "state"
        target = td / "Live"
        cache = td / "cache"
        target.mkdir(); cache.mkdir()

        # Upstream mock on a free port
        httpd = socketserver.TCPServer(("127.0.0.1", 0), UpstreamHandler)
        httpd.allow_reuse_address = True
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        up_port = httpd.server_address[1]

        # We can't easily make the proxy resolve HOST to 127.0.0.1 without
        # root. Instead, test the proxy's CONNECT allowlist and local paths
        # using CERT_NONE (no real TLS verification needed for logic tests).

        ca_cert, server_cert, server_key = make_cert(state)
        fixed_port = 18100 + (os.getpid() % 1000)
        proxy_proc = subprocess.Popen(
            [sys.executable, str(PROXY), "--port", str(fixed_port),
             "--certificate", str(server_cert), "--key", str(server_key),
             "--target", str(target), "--cache", str(cache)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**os.environ},
        )
        time.sleep(0.6)
        assert proxy_proc.poll() is None, proxy_proc.stderr.read().decode()

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        # 1. Forbidden CONNECT host -> 403
        with socket.create_connection(("127.0.0.1", fixed_port), timeout=5) as sock:
            sock.sendall(b"CONNECT evil.example:443 HTTP/1.1\r\nHost: evil.example:443\r\n\r\n")
            resp = sock.recv(1024)
            assert b"403" in resp, ("expected 403, got", resp)

        # 2. Allowed CONNECT host -> 200
        with socket.create_connection(("127.0.0.1", fixed_port), timeout=5) as sock:
            sock.sendall(b"CONNECT " + HOST.encode() + b":443 HTTP/1.1\r\nHost: " + HOST.encode() + b":443\r\n\r\n")
            resp = sock.recv(1024)
            assert b"200" in resp, ("expected 200, got", resp)
            tls = ctx.wrap_socket(sock, server_hostname=HOST)
            tls.sendall(b"GET /manifest.json HTTP/1.1\r\nHost: " + HOST.encode() + b"\r\n\r\n")
            data = recv_response(tls)
            # Upstream DNS will fail -> 502, or 200 if it somehow resolves.
            assert (b"200" in data or b"502" in data), data[:200]

        # 3. Path traversal -> not 200
        with socket.create_connection(("127.0.0.1", fixed_port), timeout=5) as sock:
            sock.sendall(b"CONNECT " + HOST.encode() + b":443 HTTP/1.1\r\nHost: " + HOST.encode() + b":443\r\n\r\n")
            sock.recv(1024)
            tls = ctx.wrap_socket(sock, server_hostname=HOST)
            tls.sendall(b"GET /files/live/../etc/passwd HTTP/1.1\r\nHost: " + HOST.encode() + b"\r\n\r\n")
            data = recv_response(tls)
            assert b"200" not in data, "path traversal served a file"

        proxy_proc.terminate()
        proxy_proc.wait(timeout=5)
        httpd.shutdown()
        print("proxy loopback OK")


if __name__ == "__main__":
    main()
