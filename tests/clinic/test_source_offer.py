"""Source offer (AGPL §13): where the running revision comes from."""

import io
import shutil
import subprocess
import tarfile
from pathlib import Path

from src.config.version import SOURCE_REPOSITORY_URL, get_source_url

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def test_build_argument_wins_over_the_archive_file(tmp_path, monkeypatch):
    (tmp_path / "REVISION").write_text("f" * 40 + "\n", encoding="utf-8")
    monkeypatch.setenv("PLOUDRLI_REVISION", COMMIT)
    assert get_source_url(tmp_path) == f"{SOURCE_REPOSITORY_URL}/tree/{COMMIT}"


def test_unknown_revision_falls_back_to_the_repository(tmp_path, monkeypatch):
    monkeypatch.setenv("PLOUDRLI_REVISION", "")
    shutil.copy(ROOT / "REVISION", tmp_path / "REVISION")
    (tmp_path / "REVISION").write_text("$Format:%H$\n", encoding="utf-8")
    assert get_source_url(tmp_path) == SOURCE_REPOSITORY_URL


def test_git_archive_carries_the_commit_into_the_release(tmp_path, monkeypatch):
    monkeypatch.setenv("PLOUDRLI_REVISION", "")
    repo, release = tmp_path / "repo", tmp_path / "release"
    repo.mkdir()
    for name in ("REVISION", ".gitattributes"):
        shutil.copy(ROOT / name, repo / name)

    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo)

    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "synthetic")
    commit = git("rev-parse", "HEAD").decode().strip()
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "HEAD"))) as archive:
        archive.extractall(release, filter="data")
    assert get_source_url(release) == f"{SOURCE_REPOSITORY_URL}/tree/{commit}"
