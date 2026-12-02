import shutil
import subprocess
import threading
import time
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar, NamedTuple

import pytest

from headlesstarry_hooks import check_markdown_links


class Result(NamedTuple):
    returncode: int
    stdout: str


Run = Callable[..., Result]


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Run:
    """Call main(argv) in-process from a working directory, as pre-commit runs it from the repo root."""

    def call(cwd: Path, *args: str) -> Result:
        monkeypatch.chdir(cwd)
        capsys.readouterr()
        code = check_markdown_links.main(list(args))
        return Result(code, capsys.readouterr().out)

    return call


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


class Handler(BaseHTTPRequestHandler):
    hits: ClassVar[dict[str, int]] = {}
    user_agents: ClassVar[set[str]] = set()

    def do_GET(self) -> None:
        Handler.hits[self.path] = Handler.hits.get(self.path, 0) + 1
        Handler.user_agents.add(self.headers.get("User-Agent", ""))
        if self.path == "/slow":
            time.sleep(0.25)
        elif self.path == "/flaky" and Handler.hits[self.path] == 1:
            self.send_error(503)
            return
        elif self.path == "/dead":
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture
def stub() -> Iterator[str]:
    Handler.hits = {}
    Handler.user_agents = set()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_valid_relative_links_pass_and_code_fences_are_ignored(tmp_path: Path, run: Run) -> None:
    write(tmp_path / "docs" / "other.md", "# Other\n")
    write(tmp_path / "README.md", "[a](docs/other.md) [b](docs/other.md#top) [c](#here) [d](mailto:x@example.com)\n```\n[gone](missing.md)\n```\n")
    result = run(tmp_path, "README.md")
    assert result.returncode == 0
    assert result.stdout == ""


def test_broken_relative_link_fails_with_location(tmp_path: Path, run: Run) -> None:
    write(tmp_path / "README.md", "ok\n[gone](missing.md)\n")
    result = run(tmp_path, "README.md")
    assert result.returncode == 1
    assert "README.md:2: broken link missing.md" in result.stdout


def test_path_outside_repository_is_skipped(tmp_path: Path, run: Run) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    write(tmp_path / "outside.md", "[gone](missing.md)\n")
    result = run(repo, "../outside.md")
    assert result.returncode == 0
    assert "outside the repository, skipped" in result.stdout


def test_external_links_are_not_fetched_offline(tmp_path: Path, run: Run, stub: str) -> None:
    write(tmp_path / "README.md", f"[dead]({stub}/dead)\n")
    result = run(tmp_path, "README.md")
    assert result.returncode == 0
    assert Handler.hits == {}


def test_online_reports_dead_urls_after_one_retry_and_keeps_good_ones(tmp_path: Path, run: Run, stub: str) -> None:
    write(tmp_path / "README.md", f"[ok]({stub}/ok)\n[dead]({stub}/dead)\n[flaky]({stub}/flaky)\n[gone](missing.md)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert f"README.md:2: dead link {stub}/dead" in result.stdout
    assert "README.md:4: broken link missing.md" in result.stdout
    assert len(result.stdout.splitlines()) == 2  # the reachable and the flaky URL pass
    assert Handler.hits["/dead"] == 2
    assert Handler.hits["/flaky"] == 2
    assert Handler.user_agents == {"Mozilla/5.0 (compatible; headlesstarry-link-check)"}


def test_online_fetches_each_url_once(tmp_path: Path, run: Run, stub: str) -> None:
    write(tmp_path / "README.md", f"[a]({stub}/ok)\n")
    write(tmp_path / "OTHER.md", f"[b]({stub}/ok) [c]({stub}/ok)\n")
    result = run(tmp_path, "--online", "README.md", "OTHER.md")
    assert result.returncode == 0
    assert Handler.hits == {"/ok": 1}


def test_online_timing_out_url_fails(tmp_path: Path, run: Run, stub: str) -> None:
    write(tmp_path / "README.md", f"[slow]({stub}/slow)\n")
    result = run(tmp_path, "--online", "--timeout", "0.08", "README.md")
    assert result.returncode == 1
    assert f"dead link {stub}/slow" in result.stdout


def test_console_script_reports_a_broken_link(tmp_path: Path) -> None:
    script = shutil.which("check-markdown-links")
    assert script is not None, "the check-markdown-links console script is not installed"
    write(tmp_path / "README.md", "[gone](missing.md)\n")
    result = subprocess.run([script, "README.md"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 1
    assert "README.md:1: broken link missing.md" in result.stdout
