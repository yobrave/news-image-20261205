"""Entry builder for news-image-20261205.

Validates the bundled entry.png against the competition limits and copies it
byte-for-byte into the grader's output directory, then emits a JSON receipt.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_FILE_BYTES = 1 * 1024 * 1024
MAX_DIM = 1024


def fail(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


def ihdr_size(fh):
    """Parse IHDR and return (width, height), or None when malformed."""
    sig = fh.read(8)
    if sig != PNG_MAGIC:
        return None
    chunk_len = fh.read(4)
    chunk_type = fh.read(4)
    if len(chunk_len) != 4 or len(chunk_type) != 4:
        return None
    if chunk_type != b"IHDR" or int.from_bytes(chunk_len, "big") != 13:
        return None
    data = fh.read(8)
    if len(data) != 8:
        return None
    w = int.from_bytes(data[0:4], "big")
    h = int.from_bytes(data[4:8], "big")
    return w, h


def digest_of(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def run():
    here = Path(__file__).resolve().parent
    src = here / "entry.png"

    if not src.exists():
        return fail(f"missing source image: {src}")

    nbytes = src.stat().st_size
    if nbytes == 0:
        return fail("source image is empty")
    if nbytes > MAX_FILE_BYTES:
        return fail(f"source image {nbytes} bytes exceeds {MAX_FILE_BYTES}")

    with src.open("rb") as fh:
        dims = ihdr_size(fh)
    if dims is None:
        return fail("source image is not a well-formed PNG (bad IHDR)")
    width, height = dims
    if width > MAX_DIM or height > MAX_DIM:
        return fail(f"dimensions {width}x{height} exceed {MAX_DIM}x{MAX_DIM}")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    target_dir = Path(out_dir) if out_dir else here / "out"
    target_dir.mkdir(parents=True, exist_ok=True)
    dst = target_dir / "entry.png"

    payload = src.read_bytes()
    dst.write_bytes(payload)

    if dst.stat().st_size != nbytes:
        return fail("size differs after copy")
    if digest_of(dst) != digest_of(src):
        return fail("sha256 differs after copy")

    print(json.dumps({
        "ok": True,
        "copied": str(dst),
        "width": width,
        "height": height,
        "bytes": nbytes,
        "sha256": digest_of(dst),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(run())
