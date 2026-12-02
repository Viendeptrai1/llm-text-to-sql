"""The --expect-adapter guard must refuse an endpoint serving another model."""

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from vitext2sql.run import check_endpoint

SFT = "66ca5fea1ad470f066866558d03a64ce863e534006ff1311f6d0e8f2ae69aab4"


def serve(health: dict):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = json.dumps(health).encode()
            self.send_response(200 if self.path == "/health" else 404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/v1"


def test_accepts_the_expected_adapter():
    server, url = serve({"status": "ready", "adapter_sha256": SFT})
    try:
        assert check_endpoint(url, SFT.upper())["adapter_sha256"] == SFT
    finally:
        server.shutdown()


def test_refuses_base_model_when_adapter_expected():
    server, url = serve({"status": "ready", "adapter_sha256": None})
    try:
        with pytest.raises(SystemExit, match="Wrong port or model"):
            check_endpoint(url, SFT)
        assert check_endpoint(url, "none")["adapter_sha256"] is None
    finally:
        server.shutdown()


def test_refuses_endpoint_that_is_not_ready():
    server, url = serve({"status": "loading", "adapter_sha256": SFT})
    try:
        with pytest.raises(SystemExit):
            check_endpoint(url, SFT)
    finally:
        server.shutdown()


def test_unreachable_endpoint_stops_the_run():
    with pytest.raises(SystemExit, match="Cannot read"):
        check_endpoint("http://127.0.0.1:9/v1", SFT)


@pytest.mark.parametrize("sql_workers", [1, 3])
def test_shards_partition_the_examples(tmp_path, monkeypatch, sql_workers):
    from vitext2sql import run

    ids = [f"q{i}" for i in range(7)]

    class Ex:
        def __init__(self, i):
            self.id, self.db_id = i, "db"

    seen = []
    evaluated = []
    for k in range(2):
        argv = [
            "--dataset",
            "vibird",
            "--method",
            "gold",
            "--shard",
            f"{k}/2",
            "--out",
            str(tmp_path / str(k)),
            "--workers",
            "16",
            "--eval-workers",
            str(sql_workers),
        ]
        monkeypatch.setattr("sys.argv", ["vits-run", *argv])
        monkeypatch.setattr(run, "select_examples", lambda _: [Ex(i) for i in ids])
        captured: dict = {}

        def gold(ex, llm, cfg, captured=captured):
            return captured.setdefault(ex.id, {"sql": ""})

        monkeypatch.setattr(run, "evaluate_file", lambda *args: evaluated.append(args[2]) or {})
        monkeypatch.setattr(run, "print_metrics", lambda _: None)
        monkeypatch.setattr(run, "METHODS", {"gold": gold})
        run.main()
        seen.append(set(captured))
    assert seen[0] | seen[1] == set(ids) and not seen[0] & seen[1]
    assert seen[0] == {"q0", "q2", "q4", "q6"}
    assert evaluated == [sql_workers, sql_workers]


def test_shard_argument_is_validated():
    from vitext2sql.run import parse_shard

    assert parse_shard("1/2") == (1, 2)
    for bad in ("2/2", "x", "1/0"):
        with pytest.raises(argparse.ArgumentTypeError):
            parse_shard(bad)
