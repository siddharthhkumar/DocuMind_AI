"""
File utility helpers.
"""

import hashlib
import uuid
from pathlib import Path


def generate_document_id() -> str:
    """Generate a unique document ID."""
    return str(uuid.uuid4())


def compute_file_hash(file_path: Path) -> str:
    """Compute SHA-256 hash of a file for deduplication."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def safe_filename(filename: str) -> str:
    """Sanitize a filename to prevent path traversal."""
    # Remove path separators and dangerous chars
    safe = "".join(
        c if c.isalnum() or c in "._- " else "_"
        for c in Path(filename).name
    )
    return safe.strip() or "document"


def format_file_size(size_bytes: int) -> str:
    """Human-readable file size."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
