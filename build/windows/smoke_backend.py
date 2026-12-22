"""Launch the frozen worker and verify its local health endpoint on Windows."""
import json
import os
import queue
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path


def main() -> None:
    if os.name != "nt":
        raise SystemExit("This smoke test must run on Windows.")
    root = Path(__file__).resolve().parents[2]
    exe = root / "dist-backend" / "jarvis-backend" / "jarvis-backend.exe"
    if not exe.is_file():
        raise SystemExit(f"Frozen backend not found: {exe}")

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    with tempfile.TemporaryDirectory(prefix="jarvis-smoke-") as data_dir:
        env = os.environ.copy()
        env.update({
            "JARVIS_PORT": str(port),
            "JARVIS_DATA_DIR": str(Path(data_dir) / "data"),
            "JARVIS_WEATHER_ENABLED": "false",
            "JARVIS_VOICE_ENABLED": "false",
            "JARVIS_CAMERA_ENABLED": "false",
            "PYTHONUTF8": "1",
        })
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.Popen(
            [str(exe)],
            cwd=data_dir,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=creationflags,
        )
        lines: queue.Queue[str] = queue.Queue()

        def read_bootstrap() -> None:
            assert proc.stdout is not None
            lines.put(proc.stdout.readline())

        reader = threading.Thread(target=read_bootstrap, daemon=True)
        reader.start()
        try:
            try:
                line = lines.get(timeout=60)
            except queue.Empty as exc:
                stderr = proc.stderr.read(8000) if proc.stderr else ""
                raise RuntimeError(f"Backend did not announce readiness. {stderr}") from exc
            if not line:
                stderr = proc.stderr.read(8000) if proc.stderr else ""
                raise RuntimeError(f"Backend exited before readiness. {stderr}")
            bootstrap = json.loads(line)
            if bootstrap.get("port") != port or not bootstrap.get("token"):
                raise RuntimeError("Backend bootstrap record is invalid.")

            request = urllib.request.Request(f"http://127.0.0.1:{port}/health")
            deadline = time.monotonic() + 15
            health = None
            while time.monotonic() < deadline:
                try:
                    with urllib.request.urlopen(request, timeout=2) as response:
                        health = json.loads(response.read().decode("utf-8"))
                    break
                except Exception:
                    time.sleep(0.25)
            if not health or health.get("ok") is not True:
                raise RuntimeError(f"Health check failed: {health!r}")
            print(f"PASS: frozen worker started; health={health}; port={port}")
        finally:
            if proc.stdin and proc.poll() is None:
                proc.stdin.close()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
            if proc.returncode not in (0, None):
                stderr = proc.stderr.read(8000) if proc.stderr else ""
                raise RuntimeError(f"Backend shutdown exit={proc.returncode}: {stderr}")


if __name__ == "__main__":
    main()
