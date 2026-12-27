"""Check Markdown links: relative paths always, external URLs too with --online."""

import argparse
import http.client
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

# An inline link or image, `[text](target "optional title")`; group 1 is the target.
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
# Any URI scheme (https:, mailto:, ...): not a relative path, so never checked on disk.
EXTERNAL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
# The subset of EXTERNAL that --online fetches.
WEB = re.compile(r"^https?://", re.IGNORECASE)
# The subset of WEB that --online skips: GitHub answers 404 to an anonymous request for a
# private HeadlessTarry repo, so only an authenticated request could check these URLs.
HEADLESSTARRY_GITHUB = re.compile(r"^https?://github\.com/HeadlessTarry(?:[/?#]|$)", re.IGNORECASE)
DEFAULT_TIMEOUT = 5.0
USER_AGENT = "Mozilla/5.0 (compatible; headlesstarry-link-check)"
# The site refused the automated request, which does not show that the page is gone.
REFUSALS = frozenset({403, 429})


class Link(NamedTuple):
    file: str
    line: int
    target: str


class Failure(NamedTuple):
    refused: bool
    reason: str


def links(path: Path) -> list[Link]:
    """Every link target outside code fences, with its line number."""
    found: list[Link] = []
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            found.extend(Link(path.name, number, target) for target in LINK.findall(line))
    return found


def broken_links(path: Path) -> list[Link]:
    broken = []
    for link in links(path):
        if EXTERNAL.match(link.target) or link.target.startswith("#"):
            continue
        file_part = link.target.split("#", 1)[0]
        if not (path.parent / file_part).exists():
            broken.append(link)
    return broken


def fetch_failure(url: str, timeout: float) -> Failure | None:
    """Fetch the URL, with one retry after a failure; None when it answers, else why the last attempt failed."""
    # S310 (URL scheme audit) is suppressed below: main() fetches only http(s) URLs, see WEB.
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    failure = None
    for _attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout):  # noqa: S310
                return None
        except urllib.error.HTTPError as error:
            failure = Failure(error.code in REFUSALS, f"HTTP {error.code}")
        except urllib.error.URLError as error:
            failure = Failure(refused=False, reason=str(error.reason))
        # OSError also covers TimeoutError; HTTPException covers a reply that is not valid HTTP.
        except (OSError, ValueError, http.client.HTTPException) as error:
            # Some messages quote the server's line ending; keep the report to one line.
            failure = Failure(refused=False, reason=" ".join(str(error).split()))
    return failure


def online_failures(pending: list[Link], timeout: float) -> list[tuple[Link, Failure]]:
    """The pending links whose URL did not answer, each with why; each URL is fetched once."""
    urls = sorted({link.target for link in pending})
    with ThreadPoolExecutor(max_workers=8) as pool:
        failures = dict(zip(urls, pool.map(lambda url: fetch_failure(url, timeout), urls), strict=True))
    return [(link, failure) for link in pending if (failure := failures[link.target])]


def report_online_failures(pending: list[Link], timeout: float) -> bool:
    """Print each pending link whose URL did not answer; True when any of them is dead."""
    dead = False
    for link, failure in online_failures(pending, timeout):
        label = "unverified" if failure.refused else "dead"
        print(f"{link.file}:{link.line}: {label} link {link.target} ({failure.reason})")
        dead = dead or not failure.refused
    return dead


def main(argv: list[str] | None = None) -> int:
    """Check the Markdown files named in argv (default: the command line); 1 when a link is broken or dead, 0 otherwise."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="also fetch external http(s) URLs")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per fetch attempt")
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    root = Path.cwd().resolve()
    failed = False
    pending: list[Link] = []
    for name in args.paths:
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            print(f"{name}: outside the repository, skipped")
            continue
        for link in broken_links(path):
            print(f"{name}:{link.line}: broken link {link.target}")
            failed = True
        if not args.online:
            continue
        for link in links(path):
            if HEADLESSTARRY_GITHUB.match(link.target):
                print(f"{name}:{link.line}: skipped link {link.target} (HeadlessTarry URLs need a token)")
            elif WEB.match(link.target):
                pending.append(link._replace(file=name))

    dead = report_online_failures(pending, args.timeout)
    return 1 if failed or dead else 0
