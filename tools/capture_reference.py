#!/usr/bin/env python
"""Re-capture inputs/design/reference.png from the reference solution.

    python tools/capture_reference.py
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from verify import Browser, serve, DESIGN, ROOT, PORT  # noqa: E402


def main():
    os.makedirs(DESIGN, exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="loader_capture_")
    b = Browser(tmp)
    try:
        b.viewport(1440, 900)
        b.go(f"http://127.0.0.1:{PORT}/solution/index.html?loader=signal-wave&t=600")
        out = os.path.join(DESIGN, "reference.png")
        sha = b.shot(out)
        print("captured", out, "sha256=" + sha)
    finally:
        b.close()
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
