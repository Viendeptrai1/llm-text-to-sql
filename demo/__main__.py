"""Run the local ViSQL web app with a cached MLX checkpoint or an existing endpoint."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import time
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError
from openai import APIError, APITimeoutError

from .service import (
    DATABASES,
    MAX_EVIDENCE,
    MAX_QUESTION,
    MODEL_REPO,
    MODEL_REVISION,
    MODES,
    Model,
    config,
    descriptions,
    metadata,
    run_question,
)

STATIC = Path(__file__).resolve().parent / "static"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
ADDRESS = "127.0.0.1"


def wait_for_model(process: subprocess.Popen, url: str) -> None:
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("MLX đã dừng khi khởi động. Xem log phía trên.")
        try:
            with urlopen(f"{url}/models", timeout=1):
                return
        except (URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError("MLX chưa sẵn sàng sau 45 giây.")


@contextmanager
def connect_model():
    url = os.environ.get("VISQL_MODEL_URL")
    if url:
        name = os.environ.get("VISQL_MODEL", MODEL_REPO)
        yield Model(
            url,
            name,
            os.environ.get("VISQL_MODEL_LABEL", name),
            os.environ.get("VISQL_MODEL_API_KEY", "EMPTY"),
        )
        return

    executable = shutil.which("mlx_lm.server")
    if not executable:
        raise RuntimeError("Cần cài mlx-lm hoặc cấu hình VISQL_MODEL_URL. Xem demo/README.md.")
    try:
        snapshot = snapshot_download(MODEL_REPO, revision=MODEL_REVISION, local_files_only=True)
    except LocalEntryNotFoundError as error:
        raise RuntimeError(
            "Chưa có checkpoint BF16 trong cache Hugging Face. Xem demo/README.md."
        ) from error

    with socket.socket() as port_socket:
        port_socket.bind((ADDRESS, 0))
        port = port_socket.getsockname()[1]
    url = f"http://{ADDRESS}:{port}/v1"
    print("Đang mở Qwen2.5-Coder-3B BF16 qua MLX…", flush=True)
    process = subprocess.Popen(
        [
            executable,
            "--model",
            snapshot,
            "--host",
            ADDRESS,
            "--port",
            str(port),
            "--allowed-origins",
            "http://127.0.0.1",
            "--decode-concurrency",
            "1",
            "--prompt-concurrency",
            "1",
            "--prompt-cache-size",
            "4",
        ],
        env=os.environ | {"HF_HUB_OFFLINE": "1"},
    )
    try:
        wait_for_model(process, url)
        yield Model(url, "default_model", "Qwen2.5-Coder-3B · BF16", "EMPTY")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


class Server(ThreadingHTTPServer):
    def __init__(self, port: int, model: Model):
        super().__init__((ADDRESS, port), Handler)
        self.model = model
        bound_port = self.server_address[1]
        self.hosts = {f"{hostname}:{bound_port}" for hostname in (ADDRESS, "localhost")}


class Handler(BaseHTTPRequestHandler):
    server: Server

    def respond(self, code: int, body: bytes, media_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def json(self, data: dict, code: int = HTTPStatus.OK) -> None:
        self.respond(code, json.dumps(data, ensure_ascii=False).encode(), "application/json")

    def valid_host(self) -> bool:
        if self.headers.get("Host") in self.server.hosts:
            return True
        self.json({"error": "ViSQL chỉ phục vụ trên máy này."}, HTTPStatus.FORBIDDEN)
        return False

    def do_GET(self) -> None:
        if not self.valid_host():
            return
        path = urlsplit(self.path).path
        if path in ASSETS:
            filename, media_type = ASSETS[path]
            self.respond(HTTPStatus.OK, (STATIC / filename).read_bytes(), media_type)
        elif path == "/api/config":
            self.json(config(self.server.model))
        elif path.startswith("/api/schema/"):
            database = DATABASES.get(path.rsplit("/", 1)[1])
            if not database or not database.path.is_file():
                self.json({"error": "Không tìm thấy cơ sở dữ liệu."}, HTTPStatus.NOT_FOUND)
                return
            try:
                self.json(metadata(database))
            except (OSError, RuntimeError):
                self.json(
                    {"error": "Không đọc được schema SQLite."}, HTTPStatus.INTERNAL_SERVER_ERROR
                )
        else:
            self.json({"error": "Không tìm thấy trang."}, HTTPStatus.NOT_FOUND)

    def read_query(self) -> dict | None:
        request_origin = self.headers.get("Origin")
        allowed_origin = f"http://{self.headers['Host']}"
        if request_origin and request_origin != allowed_origin:
            self.json({"error": "Yêu cầu phải đến từ ViSQL."}, HTTPStatus.FORBIDDEN)
            return None
        if self.headers.get_content_type() != "application/json":
            self.json({"error": "Cần gửi JSON."}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16_384:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except (ValueError, TimeoutError):
            self.json({"error": "Yêu cầu không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return None
        return payload

    def do_POST(self) -> None:
        if not self.valid_host():
            return
        if urlsplit(self.path).path != "/api/query":
            self.json({"error": "Không tìm thấy API."}, HTTPStatus.NOT_FOUND)
            return
        self.connection.settimeout(15)
        payload = self.read_query()
        if payload is None:
            return
        name, question = payload.get("database"), payload.get("question")
        evidence = payload.get("evidence", "")
        mode, use_descriptions = payload.get("mode"), payload.get("descriptions", False)
        database = DATABASES.get(name) if isinstance(name, str) else None
        if not database or not database.path.is_file():
            self.json({"error": "Hãy chọn cơ sở dữ liệu có sẵn."}, HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(question, str) or not 0 < len(question.strip()) <= MAX_QUESTION:
            self.json(
                {"error": f"Câu hỏi cần từ 1 đến {MAX_QUESTION:,} ký tự."},
                HTTPStatus.BAD_REQUEST,
            )
            return
        if not isinstance(evidence, str) or len(evidence) > MAX_EVIDENCE:
            self.json(
                {"error": f"Kiến thức ngoài tối đa {MAX_EVIDENCE:,} ký tự."},
                HTTPStatus.BAD_REQUEST,
            )
            return
        if mode not in MODES:
            self.json({"error": "Chế độ phản hồi không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(use_descriptions, bool) or (use_descriptions and descriptions() is None):
            self.json({"error": "Chưa có file mô tả cột."}, HTTPStatus.BAD_REQUEST)
            return
        model = self.server.model
        if not model.lock.acquire(blocking=False):
            self.json({"error": "Mô hình đang xử lý một truy vấn khác."}, HTTPStatus.CONFLICT)
            return
        try:
            result = run_question(
                database, question.strip(), evidence.strip(), mode, use_descriptions, model
            )
        except APITimeoutError:
            self.json(
                {"error": "Mô hình phản hồi quá lâu. Hãy thử lại."}, HTTPStatus.GATEWAY_TIMEOUT
            )
        except APIError:
            self.json(
                {"error": "Không nhận được phản hồi từ mô hình. Kiểm tra endpoint rồi thử lại."},
                HTTPStatus.BAD_GATEWAY,
            )
        except (OSError, RuntimeError, ValueError):
            self.json({"error": "Không xử lý được truy vấn này."}, HTTPStatus.INTERNAL_SERVER_ERROR)
        else:
            self.json(result)
        finally:
            model.lock.release()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="port for the web app")
    args = parser.parse_args()
    try:
        with connect_model() as model, Server(args.port, model) as server:
            print(f"ViSQL web app · http://{ADDRESS}:{server.server_address[1]}", flush=True)
            server.serve_forever(poll_interval=0.25)
    except (OSError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
