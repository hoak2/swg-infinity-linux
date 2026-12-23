#!/usr/bin/env python3

import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("state_dir", type=Path)
    parser.add_argument("prefix", type=Path)
    return parser.parse_args()


def run(command: list[str], env: dict[str, str]) -> None:
    subprocess.run(command, check=True, env=env, stdout=sys.stderr)


def atomic_write_text(path: Path, text: str, errors: str = "strict") -> None:
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors=errors) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def format_hex_blob(data: bytes) -> str:
    values = [f"{byte:02x}" for byte in data]
    lines = []
    for offset in range(0, len(values), 16):
        chunk = values[offset : offset + 16]
        lines.append(",".join(chunk))
    return ",\\\n  ".join(lines)


def certificate_blob(der_certificate: bytes, thumbprint: bytes) -> bytes:
    return (
        (3).to_bytes(4, "little")
        + (1).to_bytes(4, "little")
        + (20).to_bytes(4, "little")
        + thumbprint
        + (32).to_bytes(4, "little")
        + (1).to_bytes(4, "little")
        + len(der_certificate).to_bytes(4, "little")
        + der_certificate
    )


def main() -> None:
    os.umask(0o077)
    args = parse_args()
    args.state_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(args.state_dir, 0o700)

    ca_key = args.state_dir / "ca.key"
    ca_cert = args.state_dir / "ca.crt"
    server_key = args.state_dir / "server.key"
    server_csr = args.state_dir / "server.csr"
    server_cert = args.state_dir / "server.crt"
    server_ext = args.state_dir / "server.ext"
    ca_ok = ca_cert.is_file() and ca_key.is_file()
    if ca_ok:
        ext_result = subprocess.run(
            ["openssl", "x509", "-in", str(ca_cert), "-noout", "-text"],
            capture_output=True, text=True,
        )
        has_extensions = (
            "X509v3 Subject Key Identifier" in ext_result.stdout
            and "X509v3 Authority Key Identifier" in ext_result.stdout
        )
        if not has_extensions:
            ca_ok = False
        else:
            verify = subprocess.run(
                ["openssl", "x509", "-in", str(ca_cert), "-noout", "-checkend", "86400"],
                capture_output=True,
            )
            key_check = subprocess.run(
                ["openssl", "rsa", "-in", str(ca_key), "-check", "-noout"],
                capture_output=True,
            )
            ca_ok = verify.returncode == 0 and key_check.returncode == 0

    if not ca_ok:
        for f in (ca_cert, ca_key, server_cert, server_key, server_csr, server_ext):
            f.unlink(missing_ok=True)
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
                "-addext",
                "subjectKeyIdentifier=hash",
                "-addext",
                "authorityKeyIdentifier=keyid:always,issuer",
                "-keyout",
                str(ca_key),
                "-out",
                str(ca_cert),
            ],
            os.environ.copy(),
        )
        os.chmod(ca_key, 0o600)

    server_ok = False
    if server_cert.is_file() and server_key.is_file() and ca_cert.is_file():
        ext_result = subprocess.run(
            ["openssl", "x509", "-in", str(server_cert), "-noout", "-text"],
            capture_output=True, text=True,
        )
        has_extensions = (
            "X509v3 Subject Key Identifier" in ext_result.stdout
            and "X509v3 Authority Key Identifier" in ext_result.stdout
        )
        if has_extensions:
            verify = subprocess.run(
                ["openssl", "verify", "-CAfile", str(ca_cert), str(server_cert)],
                capture_output=True,
            )
            key_check = subprocess.run(
                ["openssl", "rsa", "-in", str(server_key), "-check", "-noout"],
                capture_output=True,
            )
            sans_result = subprocess.run(
                ["openssl", "x509", "-in", str(server_cert), "-noout", "-ext", "subjectAltName"],
                capture_output=True, text=True,
            )
            server_ok = (
                verify.returncode == 0
                and key_check.returncode == 0
                and "DNS:updater.swginfinity.com" in sans_result.stdout
                and "DNS:api2.swginfinity.com" in sans_result.stdout
                and "DNS:repo.steampowered.com" in sans_result.stdout
            )

    if not server_ok:
        server_ext.write_text(
            "basicConstraints=critical,CA:FALSE\n"
            "keyUsage=critical,digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\n"
            "subjectKeyIdentifier=hash\n"
            "authorityKeyIdentifier=keyid,issuer\n"
            "subjectAltName=DNS:updater.swginfinity.com,DNS:api2.swginfinity.com,DNS:repo.steampowered.com\n",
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

    os.chmod(server_key, 0o600)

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
    der_bytes = der_cert.read_bytes()
    thumbprint = hashlib.sha1(der_bytes).digest()
    thumbprint_hex = thumbprint.hex().upper()
    system_reg = args.prefix / "system.reg"
    key = (
        "[Software\\\\Microsoft\\\\SystemCertificates\\\\ROOT"
        f"\\\\Certificates\\\\{thumbprint_hex}]"
    )
    system_text = system_reg.read_text(encoding="utf-8", errors="surrogateescape")
    if key not in system_text:
        timestamp = int(time.time())
        blob = certificate_blob(der_bytes, thumbprint)
        atomic_write_text(
            system_reg,
            system_text
            + f"\n#time={timestamp:x}\n\n{key} {timestamp}\n"
            f'#time={timestamp:x}\n"Blob"=hex:{format_hex_blob(blob)}\n',
            errors="surrogateescape",
        )

    user_reg = args.prefix / "user.reg"
    proxy_key = "[Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Internet Settings]"
    timestamp = int(time.time())
    proxy_block = (
        f"{proxy_key} {timestamp}\n"
        f'#time={timestamp:x}\n"ProxyEnable"=dword:00000001\n'
        '"ProxyServer"="http://127.0.0.1:18080"\n'
        '"ProxyOverride"="<local>"\n'
    )
    text = user_reg.read_text(encoding="utf-8", errors="surrogateescape")
    # Replace every existing section (incl. its #time line) so repeated runs stay idempotent.
    section = re.compile(
        rf"(?:^#time=[0-9a-f]+\n\n?)?^{re.escape(proxy_key)}[^\n]*\n(?:(?!\[)[^\n]*\n)*",
        re.MULTILINE,
    )
    text = section.sub("", text).rstrip("\n") + "\n"
    text += f"\n#time={timestamp:x}\n\n{proxy_block}"
    atomic_write_text(user_reg, text, errors="surrogateescape")

    print(ca_cert)
    print(server_cert)
    print(server_key)


if __name__ == "__main__":
    main()
