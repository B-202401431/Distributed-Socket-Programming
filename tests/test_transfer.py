"""Loopback integration tests using synthetic files and SHA-256 verification."""
import argparse
import hashlib
import os
from pathlib import Path
import random
import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def port_number():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

def transfer(case, probability, lanes=1):
    with tempfile.TemporaryDirectory(prefix="file-transfer-") as tmp:
        root = Path(tmp)
        source = root / "dataset" / "demo"
        source.mkdir(parents=True)
        rng = random.Random(42)
        for i, size in enumerate((0, 17, 65536, 131101, 524288, 230000)):
            (source / f"sample{i}.bin").write_bytes(rng.randbytes(size))
        expected = {p.name: digest(p) for p in source.iterdir()}
        port = port_number()
        args = [str(ROOT / case / "server"), str(port), str(source.parent)]
        args.append("multi" if case == "Part1" else str(probability))
        with (root / "server.log").open("w+") as log:
            server = subprocess.Popen(args, stdout=log, stderr=log)
            try:
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    if server.poll() is not None:
                        raise RuntimeError("Server exited during startup")
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                            break
                    except OSError:
                        time.sleep(0.05)
                else:
                    raise RuntimeError("Server readiness timeout")
                cmd = [str(ROOT / case / "client"), "127.0.0.1", str(port), "demo", str(root / "out")]
                if case == "Part2_Case2_Enhanced":
                    cmd.append(str(lanes))
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=90,
                                        env={**os.environ, "FT_MAX_ATTEMPTS": "150"})
                if result.returncode:
                    raise RuntimeError(result.stdout + result.stderr)
                actual = {p.name: digest(p) for p in (root / "out" / "demo").iterdir() if p.is_file()}
                if actual != expected:
                    raise AssertionError(f"{case}: received files differ from source")
                print(f"PASS {case} p={probability} lanes={lanes}: {len(expected)} SHA-256 matches")
                print(result.stdout.strip())
            except Exception:
                log.seek(0)
                print(log.read())
                raise
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        transfer("Part2_Case2_Enhanced", 0.08, 4)
    else:
        for case in ("Part1", "Part2_Case1", "Part2_Case2", "Part2_Case2_Enhanced"):
            transfer(case, 0, 4 if case.endswith("Enhanced") else 1)
        transfer("Part2_Case2", 0.08)
        transfer("Part2_Case2_Enhanced", 0.08, 4)
    print("All requested transfers passed.")
