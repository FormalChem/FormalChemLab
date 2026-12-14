"""Raw bytes for files, deterministic canonical JSON for embedded records."""

import hashlib
import json
from pathlib import Path


def sha256_anchor(value) -> str:
    if isinstance(value, Path):
        with value.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    if not isinstance(value, bytes):
        value = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(value).hexdigest()
