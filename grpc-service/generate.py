"""Regenerate Python files using this environment's pinned compiler.

Run `python generate.py` from grpc-service (macOS, Linux or PowerShell).
Never edit items_pb2.py or items_pb2_grpc.py by hand.
"""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import subprocess
import sys

EXPECTED = {"grpcio": "1.78.0", "grpcio-tools": "1.78.0", "protobuf": "6.33.5"}


def main():
    for package, expected in EXPECTED.items():
        try:
            actual = version(package)
        except PackageNotFoundError:
            raise SystemExit("Install this lab's requirements.txt before generation.")
        if actual != expected:
            raise SystemExit(f"{package}: expected {expected}, found {actual}. Install requirements.txt.")
    root = Path(__file__).resolve().parent
    proto = root / "proto"
    subprocess.run(
        [sys.executable, "-m", "grpc_tools.protoc", f"-I{proto}",
         f"--python_out={root}", f"--grpc_python_out={root}", str(proto / "items.proto")],
        check=True,
    )
    print("Generated items_pb2.py and items_pb2_grpc.py from proto/items.proto.")


if __name__ == "__main__":
    main()
