import hashlib
import importlib.util
import json
import ssl
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch


proxy_path = Path(__file__).resolve().parents[1] / "scripts" / "tls-proxy.py"
spec = importlib.util.spec_from_file_location("tls_proxy", proxy_path)
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)


class DownloadLockTest(unittest.TestCase):
    def test_concurrent_requests_share_one_download(self):
        contents = b"game file"
        first_download_started = threading.Event()
        second_request_started = threading.Event()
        second_download_started = threading.Event()
        release_download = threading.Event()
        call_count = 0

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "manifest.json").write_text(json.dumps({
                "required": [{
                    "name": "string/en/game.tre",
                    "url": "https://example.invalid/game.tre",
                    "md5": hashlib.md5(contents).hexdigest(),
                }],
            }))
            server = proxy.ProxyServer(
                ("127.0.0.1", 0), proxy.ProxyHandler,
                ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), root, root,
            )
            handlers = [object.__new__(proxy.ProxyHandler) for _ in range(2)]
            for handler in handlers:
                handler.server = server
                handler._respond_file = lambda path: None
                handler._respond = lambda status, message: self.fail(
                    f"Unexpected response: {status} {message!r}"
                )

            def download(command, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    first_download_started.set()
                    if not release_download.wait(5):
                        raise TimeoutError("Test download was not released")
                else:
                    second_download_started.set()
                Path(command[command.index("--output") + 1]).write_bytes(contents)

            def request_again():
                second_request_started.set()
                handlers[1]._serve_game_file("string/en/game.tre")

            try:
                with patch.object(proxy.subprocess, "run", side_effect=download):
                    with ThreadPoolExecutor(max_workers=2) as executor:
                        first = executor.submit(handlers[0]._serve_game_file, "string/en/game.tre")
                        self.assertTrue(first_download_started.wait(5))
                        second = executor.submit(request_again)
                        self.assertTrue(second_request_started.wait(5))
                        try:
                            self.assertFalse(second_download_started.wait(0.5))
                        finally:
                            release_download.set()
                        first.result(timeout=5)
                        second.result(timeout=5)
                self.assertEqual(call_count, 1)
                self.assertEqual((root / "string/en/game.tre").read_bytes(), contents)
            finally:
                release_download.set()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
