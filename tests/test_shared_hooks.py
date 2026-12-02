"""The shared hooks as a consuming repo runs them: `pre-commit try-repo` against this checkout, from another git repo."""

import os
import shutil
import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar

import pytest

CHECKOUT = Path(__file__).resolve().parents[1]
# What pre-commit needs to install and run the hooks.
HOOK_FILES = [".pre-commit-hooks.yaml", "pyproject.toml", "src"]


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture(scope="module")
def hooks_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The hook files committed to a throwaway repo, since try-repo reads only what git tracks."""
    repo = tmp_path_factory.mktemp("hooks-repo")
    for name in HOOK_FILES:
        source = CHECKOUT / name
        if source.is_dir():
            shutil.copytree(source, repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(source, repo / name)
    git(repo, "init", "--quiet")
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "test: Hooks under test")
    return repo


@pytest.fixture(scope="module")
def pre_commit_home(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A pre-commit cache shared by this module's tests and kept apart from the developer's own."""
    return tmp_path_factory.mktemp("pre-commit-home")


@pytest.fixture
def consumer(tmp_path: Path) -> Path:
    """An empty git repo standing in for a repo that pins the shared hooks."""
    repo = tmp_path / "consumer"
    repo.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=repo, check=True)
    return repo


def try_repo(hooks_repo: Path, consumer: Path, pre_commit_home: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run `pre-commit try-repo <hooks_repo> [hook id] [options]` from the consumer repo."""
    subprocess.run(["git", "add", "--all"], cwd=consumer, check=True)
    env = {**os.environ, "PRE_COMMIT_HOME": str(pre_commit_home)}
    return subprocess.run(
        [sys.executable, "-m", "pre_commit", "try-repo", str(hooks_repo), *args],
        cwd=consumer,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class Handler(BaseHTTPRequestHandler):
    hits: ClassVar[dict[str, int]] = {}

    def do_GET(self) -> None:
        Handler.hits[self.path] = Handler.hits.get(self.path, 0) + 1
        self.send_error(404)

    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture
def dead_url() -> Iterator[str]:
    Handler.hits = {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/dead"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(
    ("message", "passes"),
    [
        ("feat: Add x\n", True),
        ("Add x\n", False),
        ("feat(scope): Add x\n", False),
    ],
)
def test_commit_msg_format(hooks_repo: Path, consumer: Path, pre_commit_home: Path, message: str, passes: bool) -> None:
    msg_file = consumer.parent / "COMMIT_EDITMSG"
    msg_file.write_text(message, encoding="utf-8", newline="\n")
    result = try_repo(hooks_repo, consumer, pre_commit_home, "commit-msg-format", "--hook-stage", "commit-msg", "--commit-msg-filename", str(msg_file))
    assert (result.returncode == 0) is passes, result.stdout


def test_check_markdown_links_reports_broken_relative_links_and_never_fetches(hooks_repo: Path, consumer: Path, pre_commit_home: Path, dead_url: str) -> None:
    (consumer / "README.md").write_text(f"[gone](missing.md)\n[dead]({dead_url})\n", encoding="utf-8", newline="\n")
    result = try_repo(hooks_repo, consumer, pre_commit_home, "check-markdown-links", "--all-files")
    assert result.returncode == 1, result.stdout
    assert "README.md:1: broken link missing.md" in result.stdout
    assert "dead link" not in result.stdout
    assert Handler.hits == {}


def test_check_markdown_links_online_runs_only_at_the_manual_stage_and_reports_dead_urls(hooks_repo: Path, consumer: Path, pre_commit_home: Path, dead_url: str) -> None:
    (consumer / "README.md").write_text(f"[dead]({dead_url})\n", encoding="utf-8", newline="\n")
    every_commit_time_hook = try_repo(hooks_repo, consumer, pre_commit_home, "--all-files")
    assert every_commit_time_hook.returncode == 0, every_commit_time_hook.stdout
    assert "external URLs included" not in every_commit_time_hook.stdout
    assert Handler.hits == {}

    manual = try_repo(hooks_repo, consumer, pre_commit_home, "check-markdown-links-online", "--all-files", "--hook-stage", "manual")
    assert manual.returncode == 1, manual.stdout
    assert f"README.md:1: dead link {dead_url}" in manual.stdout
    assert Handler.hits == {"/dead": 2}  # one fetch and one retry
