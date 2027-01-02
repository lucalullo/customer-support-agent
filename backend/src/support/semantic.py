"""Bounded local E5 worker. Never send a ticket to a model service."""

from __future__ import annotations

import atexit
import json
import math
import os
import selectors
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

_lock = threading.Lock()
_process: subprocess.Popen[bytes] | None = None


def enabled() -> bool:
    return bool(os.getenv("CSA_E5_PYTHON") or os.getenv("CSA_E5_DIR"))


def stop() -> None:
    global _process
    p, _process = _process, None
    if p is not None:
        p.kill()
        p.wait()
        if p.stdin:
            p.stdin.close()
        if p.stdout:
            p.stdout.close()


atexit.register(stop)


def receive(p: subprocess.Popen[bytes], end: float) -> bytes:
    assert p.stdout
    line = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(p.stdout, selectors.EVENT_READ)
        while len(line) < 1024:
            if not selector.select(max(0.0, end - time.monotonic())):
                raise TimeoutError
            chunk = os.read(p.stdout.fileno(), 1024)
            if not chunk:
                raise ValueError("Encoder stopped")
            line.extend(chunk)
            if line.endswith(b"\n"):
                return bytes(line).strip()
    raise ValueError("Invalid semantic output")


def understand(body: str) -> dict[str, Any]:
    global _process
    if not body.strip() or len(body) > 20000 or os.name != "posix":
        raise ValueError("Unsupported input or runtime")
    if not _lock.acquire(timeout=0.25):
        raise TimeoutError
    try:
        if _process is None:
            py = Path(os.environ["CSA_E5_PYTHON"])
            root = Path(os.environ["CSA_E5_DIR"])
            if not py.is_absolute() or not root.is_absolute():
                raise ValueError("Use trusted absolute paths")
            env = {
                "PATH": "/usr/bin:/bin",
                "LC_ALL": "C.UTF-8",
                "HF_HUB_OFFLINE": "1",
                "OPENBLAS_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "TOKENIZERS_PARALLELISM": "false",
            }
            _process = subprocess.Popen(
                [
                    str(py),
                    "-I",
                    "-B",
                    "-u",
                    str(Path(__file__).resolve().parents[2] / "encoder.py"),
                    str(root),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            if receive(_process, time.monotonic() + 35) != b"READY":
                raise ValueError("Encoder unavailable")
        proc = _process
        assert proc.stdin
        proc.stdin.write(json.dumps(body, ensure_ascii=False).encode() + b"\n")
        proc.stdin.flush()
        result = json.loads(receive(proc, time.monotonic() + 3))
        if (
            not isinstance(result, dict)
            or set(result) != {"topic", "gap", "hazard"}
            or result["topic"]
            not in {
                "shipping",
                "delay",
                "damage",
                "product",
                "returns",
                "technical",
                "billing",
                "privacy",
                "complaint",
                "unknown",
            }
            or result["hazard"] not in {"danger", "data", "money", "routine", "service"}
            or type(result["gap"]) is not float
            or not 0 <= result["gap"] <= 2.00001
            or not math.isfinite(result["gap"])
        ):
            raise ValueError("Invalid proposal")
        return {"topic": result["topic"], "hazard": result["hazard"], "tie": result["gap"] <= 1e-10}
    except Exception:
        stop()
        raise
    finally:
        _lock.release()
