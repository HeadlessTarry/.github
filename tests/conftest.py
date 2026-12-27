"""A local HTTP stub that stands in for the internet in the link checker's tests."""

import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

STATUSES = {"/dead": 404, "/forbidden": 403, "/throttled": 429}


@dataclass
class Stub:
    """The stub's base URL, and what it has received so far.

    Paths: `/dead` answers 404, `/forbidden` 403, `/throttled` 429, `/flaky` 503 on the first request only, and `/gone-then-forbidden` 404 then 403.
    `/garbled` answers with a line that is not HTTP, `/hangup` closes the connection without answering, `/slow` answers after 0.25 seconds, and any other path answers 200.
    """

    url: str
    hits: dict[str, int] = field(default_factory=dict)
    user_agents: set[str] = field(default_factory=set)


@pytest.fixture
def stub() -> Iterator[Stub]:
    stub = Stub(url="")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            stub.hits[self.path] = stub.hits.get(self.path, 0) + 1
            stub.user_agents.add(self.headers.get("User-Agent", ""))
            if self.path == "/slow":
                time.sleep(0.25)
            elif self.path == "/garbled":
                self.wfile.write(b"garbled\r\n")
                return
            elif self.path == "/hangup":
                return
            elif self.path == "/gone-then-forbidden":
                self.send_error(404 if stub.hits[self.path] == 1 else 403)
                return
            elif self.path == "/flaky" and stub.hits[self.path] == 1:
                self.send_error(503)
                return
            elif self.path in STATUSES:
                self.send_error(STATUSES[self.path])
                return
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    stub.url = f"http://127.0.0.1:{server.server_address[1]}"
    yield stub
    server.shutdown()
    server.server_close()
