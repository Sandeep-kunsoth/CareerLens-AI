"""Report whether the local project prerequisites are available."""

import shutil
import subprocess
import sys


def main() -> int:
    print(f"Python {sys.version.split()[0]}")
    node = shutil.which("node")
    if node is None:
        print("Node.js was not found on PATH.")
        return 1
    subprocess.run([node, "--version"], check=True)
    return 0 if sys.version_info >= (3, 12) else 1


if __name__ == "__main__":
    raise SystemExit(main())
