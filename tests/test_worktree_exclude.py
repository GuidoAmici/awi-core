"""El directorio de worktrees queda fuera del índice del checkout principal."""
import subprocess
from pathlib import Path

import pytest

import worktree as wt


def run(cwd: Path, *args: str) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    principal = tmp_path / "repo"
    principal.mkdir()
    run(principal, "git", "init", "-q", "-b", "main")
    run(principal, "git", "config", "user.email", "t@t")
    run(principal, "git", "config", "user.name", "t")
    (principal / "README.md").write_text("hola\n")
    run(principal, "git", "add", ".")
    run(principal, "git", "commit", "-qm", "inicial")
    return principal


def ignorado(principal: Path) -> bool:
    return subprocess.run(
        ["git", "check-ignore", "-q", str(wt.WORKTREES_SUBDIR / "x")], cwd=principal
    ).returncode == 0


def test_un_worktree_no_aparece_como_archivo_sin_commitear(repo):
    assert wt.exclude_worktrees(repo) is True
    run(repo, "git", "worktree", "add", "-q", "-b", "feat-a", str(repo / wt.WORKTREES_SUBDIR / "feat-a"))
    assert run(repo, "git", "status", "--porcelain") == ""


def test_es_idempotente(repo):
    wt.exclude_worktrees(repo)
    assert wt.exclude_worktrees(repo) is False
    exclude = Path(run(repo, "git", "rev-parse", "--git-path", "info/exclude"))
    if not exclude.is_absolute():
        exclude = repo / exclude
    assert exclude.read_text().count(".claude/worktrees/") == 1


def test_no_toca_un_repo_que_ya_lo_ignora_en_su_gitignore(repo):
    (repo / ".gitignore").write_text(".claude/worktrees/\n")
    assert wt.exclude_worktrees(repo) is False
    assert ignorado(repo)


def test_no_se_versiona(repo):
    wt.exclude_worktrees(repo)
    assert ignorado(repo)
    assert run(repo, "git", "status", "--porcelain") == ""
