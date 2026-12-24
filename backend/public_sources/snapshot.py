"""Build the public directory used while an older API process is still running.

Run python -m public_sources.snapshot from backend after editing the directory.
No account, archive, API or service configuration is read.
"""
import base64
import gzip
import json
from pathlib import Path

from public_sources.catalog import catalog

ASSET = Path(__file__).resolve().parents[1] / "ui/terminal/sources/snapshot.js"


def generate():
    content = json.dumps(catalog(), ensure_ascii=False, separators=(",", ":")).encode()
    payload = base64.b64encode(gzip.compress(content, mtime=0)).decode("ascii")
    return ("// Public catalog only. Regenerate with python -m public_sources.snapshot.\n"
            f"const packedDirectory = '{payload}';\n")


if __name__ == "__main__":
    ASSET.write_bytes(generate().encode())
