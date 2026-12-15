#!/usr/bin/env python3

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("state_dir", type=Path)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("wine", type=Path)
    return parser.parse_args()


def run(command: list[str], env: dict[str, str]) -> None:
    subprocess.run(command, check=True, env=env, stdout=sys.stderr)


def main() -> None:
    args = parse_args()
    args.state_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(args.state_dir, 0o700)

    ca_key = args.state_dir / "ca.key"
    ca_cert = args.state_dir / "ca.crt"
    server_key = args.state_dir / "server.key"
    server_csr = args.state_dir / "server.csr"
    server_cert = args.state_dir / "server.crt"
    server_ext = args.state_dir / "server.ext"
    if not ca_cert.is_file():
        run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "3650",
                "-subj",
                "/CN=SWG Infinity Local TLS CA",
                "-addext",
                "basicConstraints=critical,CA:TRUE",
                "-addext",
                "keyUsage=critical,keyCertSign,cRLSign",
                "-keyout",
                str(ca_key),
                "-out",
                str(ca_cert),
            ],
            os.environ.copy(),
        )

    server_has_sans = False
    if server_cert.is_file():
        result = subprocess.run(
            [
                "openssl",
                "x509",
                "-in",
                str(server_cert),
                "-noout",
                "-ext",
                "subjectAltName",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        server_has_sans = (
            "DNS:updater.swginfinity.com" in result.stdout
            and "DNS:api2.swginfinity.com" in result.stdout
        )

    if not server_has_sans:
        server_ext.write_text(
            "basicConstraints=critical,CA:FALSE\n"
            "keyUsage=critical,digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\n"
            "subjectAltName=DNS:updater.swginfinity.com,DNS:api2.swginfinity.com\n",
            encoding="utf-8",
        )
        run(
            [
                "openssl",
                "req",
                "-new",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-subj",
                "/CN=updater.swginfinity.com",
                "-keyout",
                str(server_key),
                "-out",
                str(server_csr),
            ],
            os.environ.copy(),
        )
        run(
            [
                "openssl",
                "x509",
                "-req",
                "-days",
                "3650",
                "-in",
                str(server_csr),
                "-CA",
                str(ca_cert),
                "-CAkey",
                str(ca_key),
                "-CAcreateserial",
                "-extfile",
                str(server_ext),
                "-out",
                str(server_cert),
            ],
            os.environ.copy(),
        )

    os.chmod(ca_key, 0o600)
    os.chmod(server_key, 0o600)

    env = os.environ.copy()
    env.update(
        {
            "WINEPREFIX": str(args.prefix),
            "WINEARCH": "win64",
            "WINEDEBUG": "-all",
            "WINE": str(args.wine),
            "WINELOADER": str(args.wine),
        }
    )

    der_cert = args.state_dir / "ca.der"
    run(
        [
            "openssl",
            "x509",
            "-in",
            str(ca_cert),
            "-outform",
            "DER",
            "-out",
            str(der_cert),
        ],
        os.environ.copy(),
    )
    thumbprint = hashlib.sha1(der_cert.read_bytes()).hexdigest().upper()
    certificate_hex = der_cert.read_bytes().hex().upper()
    run(
        [
            str(args.wine),
            "reg.exe",
            "add",
            (
                "HKLM\\Software\\Microsoft\\SystemCertificates\\ROOT"
                f"\\Certificates\\{thumbprint}"
            ),
            "/v",
            "Blob",
            "/t",
            "REG_BINARY",
            "/d",
            certificate_hex,
            "/f",
        ],
        env,
    )
    for name, value in (
        ("ProxyEnable", "1"),
        ("ProxyServer", "http://127.0.0.1:18080"),
        ("ProxyOverride", "<local>"),
    ):
        run(
            [
                str(args.wine),
                "reg.exe",
                "add",
                "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings",
                "/v",
                name,
                "/t",
                "REG_DWORD" if name == "ProxyEnable" else "REG_SZ",
                "/d",
                value,
                "/f",
            ],
            env,
        )

    print(ca_cert)
    print(server_cert)
    print(server_key)


if __name__ == "__main__":
    main()
