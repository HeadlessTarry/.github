import shutil
import socket
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable
from email.message import Message
from pathlib import Path
from typing import NamedTuple

import pytest

from headlesstarry_hooks import check_markdown_links
from tests.conftest import Stub


class Result(NamedTuple):
    returncode: int
    stdout: str


Run = Callable[..., Result]


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Run:
    """Call main(argv) in-process from a working directory, as prek runs it from the repo root."""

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


def test_external_links_are_not_fetched_offline(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[dead]({stub.url}/dead)\n")
    result = run(tmp_path, "README.md")
    assert result.returncode == 0
    assert stub.hits == {}


def test_online_reports_dead_urls_after_one_retry_and_keeps_good_ones(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[ok]({stub.url}/ok)\n[dead]({stub.url}/dead)\n[flaky]({stub.url}/flaky)\n[gone](missing.md)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert f"README.md:2: dead link {stub.url}/dead (HTTP 404)\n" in result.stdout
    assert "README.md:4: broken link missing.md" in result.stdout
    assert len(result.stdout.splitlines()) == 2  # the reachable and the flaky URL pass
    assert stub.hits["/dead"] == 2
    assert stub.hits["/flaky"] == 2
    assert stub.user_agents == {"Mozilla/5.0 (compatible; headlesstarry-link-check)"}


def test_online_fetches_each_url_once(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[a]({stub.url}/ok)\n")
    write(tmp_path / "OTHER.md", f"[b]({stub.url}/ok) [c]({stub.url}/ok)\n")
    result = run(tmp_path, "--online", "README.md", "OTHER.md")
    assert result.returncode == 0
    assert stub.hits == {"/ok": 1}


def test_online_timing_out_url_fails(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[slow]({stub.url}/slow)\n")
    result = run(tmp_path, "--online", "--timeout", "0.08", "README.md")
    assert result.returncode == 1
    assert result.stdout == f"README.md:1: dead link {stub.url}/slow (timed out)\n"


@pytest.mark.parametrize(("path", "status"), [("/forbidden", 403), ("/throttled", 429)])
def test_online_refused_url_is_unverified_and_passes(tmp_path: Path, run: Run, stub: Stub, path: str, status: int) -> None:
    write(tmp_path / "README.md", f"ok\n[refused]({stub.url}{path})\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 0
    assert result.stdout == f"README.md:2: unverified link {stub.url}{path} (HTTP {status})\n"
    assert stub.hits[path] == 2


def test_online_url_that_hangs_up_is_dead(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[hangup]({stub.url}/hangup)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert result.stdout == f"README.md:1: dead link {stub.url}/hangup (Remote end closed connection without response)\n"


def test_online_url_that_answers_with_something_other_than_http_is_dead(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[garbled]({stub.url}/garbled)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert result.stdout == f"README.md:1: dead link {stub.url}/garbled (garbled)\n"


def test_online_url_that_cannot_be_connected_to_is_dead(tmp_path: Path, run: Run) -> None:
    # Bound but not listening, so nothing else can take the port and every connection fails.
    with socket.socket() as closed:
        closed.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{closed.getsockname()[1]}/"
        write(tmp_path / "README.md", f"[closed]({url})\n")
        result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert result.stdout.startswith(f"README.md:1: dead link {url} (")
    assert "urlopen error" not in result.stdout


def test_online_prints_unverified_and_dead_links_together_and_fails(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[refused]({stub.url}/forbidden)\n[dead]({stub.url}/dead)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert result.stdout == (f"README.md:1: unverified link {stub.url}/forbidden (HTTP 403)\nREADME.md:2: dead link {stub.url}/dead (HTTP 404)\n")


def test_online_last_attempt_decides_how_a_url_is_reported(tmp_path: Path, run: Run, stub: Stub) -> None:
    write(tmp_path / "README.md", f"[changed]({stub.url}/gone-then-forbidden)\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 0
    assert result.stdout == f"README.md:1: unverified link {stub.url}/gone-then-forbidden (HTTP 403)\n"


@pytest.fixture
def fetched_urls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record every URL the checker tries to fetch; each fetch fails, as a 404 would."""
    urls: list[str] = []

    def urlopen(request: urllib.request.Request, timeout: float) -> None:
        urls.append(request.full_url)
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", Message(), None)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return urls


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/HeadlessTarry/ForbiddenWorkshop/issues/1",
        "https://github.com/headlesstarry/ForbiddenWorkshop/issues/1",
        "http://github.com/HeadlessTarry/ForbiddenWorkshop/issues/1",
        "https://github.com/HeadlessTarry",
    ],
)
def test_online_skips_headlesstarry_github_urls_without_fetching(tmp_path: Path, run: Run, fetched_urls: list[str], url: str) -> None:
    write(tmp_path / "README.md", f"ok\n[private]({url})\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 0
    assert result.stdout == f"README.md:2: skipped link {url} (HeadlessTarry URLs need a token)\n"
    assert fetched_urls == []


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/some-other-owner/does-not-exist-xyz",
        "https://github.com/HeadlessTarryX/repo",
        "https://example.com/HeadlessTarry/x",
        "https://raw.githubusercontent.com/HeadlessTarry/repo/main/README.md",
    ],
)
def test_online_still_fetches_urls_that_are_not_headlesstarry_github_urls(tmp_path: Path, run: Run, fetched_urls: list[str], url: str) -> None:
    write(tmp_path / "README.md", f"[other]({url})\n")
    result = run(tmp_path, "--online", "README.md")
    assert result.returncode == 1
    assert result.stdout == f"README.md:1: dead link {url} (HTTP 404)\n"
    assert fetched_urls == [url, url]  # one retry


def test_console_script_reports_a_broken_link(tmp_path: Path) -> None:
    script = shutil.which("check-markdown-links")
    assert script is not None, "the check-markdown-links console script is not installed"
    write(tmp_path / "README.md", "[gone](missing.md)\n")
    result = subprocess.run([script, "README.md"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 1
    assert "README.md:1: broken link missing.md" in result.stdout
