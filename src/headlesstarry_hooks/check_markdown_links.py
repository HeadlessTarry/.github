"""Check Markdown links: relative paths always, external URLs too with --online."""

import argparse
import re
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


class Link(NamedTuple):
    file: str
    line: int
    target: str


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


def reachable(url: str, timeout: float) -> bool:
    """Fetch the URL with the standard library; one retry after a failure."""
    # S310 (URL scheme audit) is suppressed below: main() fetches only http(s) URLs, see WEB.
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    for _attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout):  # noqa: S310
                return True
        # OSError also covers urllib.error.URLError and TimeoutError.
        except OSError, ValueError:
            continue
    return False


def online_failures(pending: list[Link], timeout: float) -> list[Link]:
    """The pending links whose URL is not reachable; each URL is fetched once."""
    urls = sorted({link.target for link in pending})
    with ThreadPoolExecutor(max_workers=8) as pool:
        alive = dict(zip(urls, pool.map(lambda url: reachable(url, timeout), urls), strict=True))
    return [link for link in pending if not alive[link.target]]


def main(argv: list[str] | None = None) -> int:
    """Check the Markdown files named in argv (default: the command line); 0 when every link is fine, 1 otherwise."""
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

    for link in online_failures(pending, args.timeout):
        print(f"{link.file}:{link.line}: dead link {link.target}")
        failed = True
    return 1 if failed else 0
