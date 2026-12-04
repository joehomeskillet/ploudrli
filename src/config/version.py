"""
Version information helper.
"""

import os
import re
import subprocess
from pathlib import Path

SOURCE_REPOSITORY_URL = "https://github.com/joehomeskillet/ploudrli"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def get_source_revision(root: Path = REPOSITORY_ROOT) -> str | None:
    """Return the full commit of the running code, or None when it is unknown.

    Order: PLOUDRLI_REVISION (image build argument), the REVISION file that
    `git archive` fills in, then the HEAD of a development checkout.
    """
    candidates = [os.environ.get("PLOUDRLI_REVISION", "")]
    revision_file = root / "REVISION"
    if revision_file.is_file():
        candidates.append(revision_file.read_text(encoding="utf-8"))
    for candidate in candidates:
        if re.fullmatch(r"[0-9a-f]{40}", candidate.strip()):
            return candidate.strip()
    # Only a checkout rooted here; never the commit of a surrounding repository.
    if not (root / ".git").exists():
        return None
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def get_source_url(root: Path = REPOSITORY_ROOT) -> str:
    """Source offer (AGPL-3.0 §13): the running commit, else the repository."""
    revision = get_source_revision(root)
    return f"{SOURCE_REPOSITORY_URL}/tree/{revision}" if revision else SOURCE_REPOSITORY_URL


def get_version():
    # Try reading VERSION file first (works in Docker)
    try:
        with open('VERSION', 'r') as f:
            return f.read().strip()
    except FileNotFoundError:
        pass
    
    # Fall back to git tags (works in development)
    try:
        import subprocess
        return subprocess.check_output(['git', 'describe', '--tags', '--abbrev=0'], 
                                     stderr=subprocess.DEVNULL).decode().strip()
    except:
        pass
    
    # Final fallback
    return "unknown"


