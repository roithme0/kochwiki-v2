"""Verify private gateway routing with isolated Docker networks."""

from __future__ import annotations

import subprocess
import tempfile
import uuid
from pathlib import Path


def docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], text=True).strip()


def main() -> None:
    suffix = uuid.uuid4().hex[:12]
    private = f"kochwiki-private-test-{suffix}"
    shared = f"kochwiki-shared-test-{suffix}"
    gateway = f"kochwiki-gateway-test-{suffix}"
    backend = f"kochwiki-backend-test-{suffix}"
    upstream = f"kochwiki-upstream-test-{suffix}"
    deployment = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "nginx.conf"
        config.write_text(
            """events {}
http {
    server {
        listen 4433 ssl;
        ssl_certificate /test/cert.pem;
        ssl_certificate_key /test/key.pem;
        location = /api/v1/embeddings { return 200 "embeddings"; }
        location / { return 200 "caddy"; }
    }
}
""",
            encoding="utf-8",
        )
        backend_config = Path(tmp) / "backend.conf"
        backend_config.write_text(
            """events {}
http {
    server {
        listen 8080;
        location = /health { return 200 "backend"; }
        location = /mcp/ { return 200 $http_host; }
        location / { return 404; }
    }
}
""",
            encoding="utf-8",
        )
        try:
            docker(
                "run",
                "--rm",
                "-v",
                f"{tmp}:/test",
                "--entrypoint",
                "openssl",
                "nginx:1.25",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                "/test/key.pem",
                "-out",
                "/test/cert.pem",
                "-days",
                "1",
                "-subj",
                "/CN=auth.home.arpa",
                "-addext",
                "subjectAltName=DNS:auth.home.arpa,DNS:ai-service-gateway",
            )
            docker("network", "create", private)
            docker("network", "create", shared)
            docker(
                "run",
                "-d",
                "--name",
                backend,
                "--network",
                private,
                "--network-alias",
                "backend",
                "-v",
                f"{backend_config}:/etc/nginx/nginx.conf:ro",
                "nginx:1.25",
            )
            docker(
                "run",
                "-d",
                "--name",
                upstream,
                "--network",
                shared,
                "--network-alias",
                "certificate-gateway",
                "--network-alias",
                "ai-service-gateway",
                "-v",
                f"{config}:/etc/nginx/nginx.conf:ro",
                "-v",
                f"{tmp}:/test:ro",
                "nginx:1.25",
            )
            docker(
                "create",
                "--name",
                gateway,
                "--network",
                private,
                "--network-alias",
                "kochwiki-private-gateway",
                "--network-alias",
                "auth.home.arpa",
                "--add-host",
                "frontend:127.0.0.1",
                "--add-host",
                "file-storage:127.0.0.1",
                "-e",
                "TLS_TERMINATING_PROXY_ENABLED=1",
                "-e",
                "AI_SERVICE_GATEWAY_URL=https://ai-service-gateway:4433",
                "-v",
                f"{deployment / 'gateway' / 'configure-ai-gateway.sh'}:/etc/nginx/configure-ai-gateway.sh:ro",
                "-v",
                f"{deployment / 'gateway' / 'nginx.conf'}:/etc/nginx/kochwiki-gateway.conf.template:ro",
                "-v",
                f"{tmp}/cert.pem:/usr/local/share/ca-certificates/certificate-gateway.crt:ro",
                "--entrypoint",
                "sh",
                "nginx:1.25",
                "-c",
                "sh /etc/nginx/configure-ai-gateway.sh && exec nginx -g 'daemon off;'",
            )
            docker("network", "connect", "--alias", "kochwiki-gateway", shared, gateway)
            docker("start", gateway)
            docker("restart", gateway)
            client = """import socket, ssl, time, urllib.request
for _ in range(50):
    try:
        with socket.create_connection(('auth.home.arpa', 4433), timeout=1):
            break
    except ConnectionRefusedError:
        time.sleep(0.1)
else:
    raise TimeoutError("KochWiki gateway did not start")

context = ssl.create_default_context(cafile='/test/cert.pem')
assert urllib.request.urlopen('https://auth.home.arpa:4433/', context=context, timeout=5).read() == b'caddy'
assert urllib.request.urlopen('http://kochwiki-private-gateway/api/v1/embeddings', timeout=5).read() == b'embeddings'
"""
            docker(
                "run",
                "--rm",
                "--network",
                private,
                "-e",
                "NO_PROXY=*",
                "-v",
                f"{tmp}:/test:ro",
                "python:3.12-alpine",
                "python",
                "-c",
                client,
            )
            isolated = """import socket, urllib.error, urllib.request
host = 'kochwiki-gateway'
try:
    socket.create_connection((host, 4433), timeout=3).close()
except OSError:
    pass
else:
    raise AssertionError('private HTTPS relay reachable on shared network')

assert urllib.request.urlopen(f'http://{host}/api/health', timeout=5).read() == b'backend'
assert urllib.request.urlopen(f'http://{host}/mcp/', timeout=5).read() == host.encode()
for path in ('/ai', '/api/v1/embeddings'):
    try:
        urllib.request.urlopen(f'http://{host}{path}', timeout=5)
    except urllib.error.HTTPError as error:
        assert error.code == 404, (path, error.code)
    else:
        raise AssertionError(f'unexpected success for {path} on shared network')
"""
            docker(
                "run",
                "--rm",
                "--network",
                shared,
                "-e",
                "NO_PROXY=*",
                "python:3.12-alpine",
                "python",
                "-c",
                isolated,
            )
            print("Private gateway forwarding and listener isolation passed")
        except Exception:
            subprocess.run(["docker", "logs", gateway], check=False)
            raise
        finally:
            subprocess.run(
                ["docker", "rm", "-f", gateway, backend, upstream],
                capture_output=True,
                check=False,
            )
            subprocess.run(
                ["docker", "network", "rm", private, shared],
                capture_output=True,
                check=False,
            )


if __name__ == "__main__":
    main()
