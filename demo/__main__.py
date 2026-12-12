"""Run the local ViSQL web app with a cached MLX checkpoint or an existing endpoint."""

from __future__ import annotations

import argparse
import hashlib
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
from threading import Lock
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError
from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    PermissionDeniedError,
)

from .service import (
    DATABASES,
    DEFAULT_LOCAL_MODEL,
    DEFAULT_MODE,
    LOCAL_MODELS,
    MAX_EVIDENCE,
    MAX_QUESTION,
    MODEL_REPO,
    MODES,
    LocalModel,
    Model,
    chat_reply,
    config,
    descriptions,
    metadata,
    route,
    run_question,
    write_answer,
)

STATIC = Path(__file__).resolve().parent / "static"
# "/" is the user chat page; "/dev" the developer page with every feedback mode and the trace.
ASSETS = {
    "/": ("chat.html", "text/html; charset=utf-8"),
    "/chat.css": ("chat.css", "text/css; charset=utf-8"),
    "/chat.js": ("chat.js", "text/javascript; charset=utf-8"),
    "/dev": ("dev.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
ADDRESS = "127.0.0.1"


def ui_version() -> str:
    """Hash of the page files: an open tab compares it to spot that the app changed under it."""
    digest = hashlib.sha256()
    for filename, _ in ASSETS.values():
        digest.update((STATIC / filename).read_bytes())
    return digest.hexdigest()[:12]


def wait_for_model(process: subprocess.Popen, url: str) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("MLX đã dừng khi khởi động. Xem log trong terminal.")
        try:
            with urlopen(f"{url}/models", timeout=1):
                return
        except (URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError("MLX chưa sẵn sàng sau 60 giây.")


def cached_snapshot(local: LocalModel) -> str | None:
    try:
        return snapshot_download(local.repo, revision=local.revision, local_files_only=True)
    except LocalEntryNotFoundError:
        return None


def stop_process(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def start_local(local: LocalModel) -> tuple[Model, subprocess.Popen]:
    executable = shutil.which("mlx_lm.server")
    if not executable:
        raise RuntimeError("Cần cài mlx-lm hoặc dùng endpoint API. Xem demo/README.md.")
    snapshot = cached_snapshot(local)
    if snapshot is None:
        raise RuntimeError(f"Chưa có {local.repo} trong cache Hugging Face. Xem demo/README.md.")
    with socket.socket() as port_socket:
        port_socket.bind((ADDRESS, 0))
        port = port_socket.getsockname()[1]
    url = f"http://{ADDRESS}:{port}/v1"
    print(f"Đang mở {local.label} qua MLX…", flush=True)
    command = [
        executable,
        "--model", snapshot,
        "--host", ADDRESS,
        "--port", str(port),
        "--allowed-origins", "http://127.0.0.1",
        "--decode-concurrency", "1",
        "--prompt-concurrency", "1",
        "--prompt-cache-size", "4",
    ]  # fmt: skip
    if local.template_args:
        command += ["--chat-template-args", json.dumps(local.template_args)]
    process = subprocess.Popen(command, env=os.environ | {"HF_HUB_OFFLINE": "1"})
    try:
        wait_for_model(process, url)
    except RuntimeError:
        stop_process(process)
        raise
    return Model(url, "default_model", local.label, "EMPTY", source=local.id), process


def check_endpoint(model: Model) -> None:
    """Fail early on a wrong URL or key; endpoints without /models are accepted."""
    try:
        model.client.with_options(timeout=10).models.list()
    except (APIConnectionError, APITimeoutError) as error:
        raise ValueError("Không kết nối được endpoint. Kiểm tra URL.") from error
    except (AuthenticationError, PermissionDeniedError) as error:
        raise ValueError("Endpoint từ chối API key.") from error
    except APIError:
        pass


class ModelManager:
    """The one model the demo is using, switchable from the settings dialog.

    MLX models run as a child process (one at a time); an API endpoint is called
    directly. API keys stay in this process's memory and are never sent to the page.
    """

    def __init__(self):
        self.model: Model | None = None
        self.process: subprocess.Popen | None = None
        self.api = {"url": "", "name": "", "label": "", "key": ""}
        self.switching = Lock()

    def use_local(self, model_id: str) -> None:
        model, process = start_local(LOCAL_MODELS[model_id])
        old = self.process
        self.model, self.process = model, process
        stop_process(old)

    def use_api(self, url: str, name: str, label: str, key: str) -> None:
        if not key and url == self.api["url"]:
            key = self.api["key"]  # a blank key field keeps the saved key
        model = Model(url, name, label or name, key or "EMPTY")
        check_endpoint(model)
        old = self.process
        self.model, self.process = model, None
        self.api = {"url": url, "name": name, "label": label, "key": key}
        stop_process(old)

    def describe(self) -> dict:
        model = self.model
        return {
            "active": model.source if model else None,
            "label": model.label if model else None,
            "local": [
                {
                    "id": local.id,
                    "label": local.label,
                    "repo": local.repo,
                    "available": cached_snapshot(local) is not None,
                }
                for local in LOCAL_MODELS.values()
            ],
            "api": {
                "url": self.api["url"],
                "name": self.api["name"],
                "label": self.api["label"],
                "has_key": bool(self.api["key"]),
            },
        }

    def close(self) -> None:
        stop_process(self.process)


@contextmanager
def model_manager(initial: str):
    manager = ModelManager()
    try:
        url = os.environ.get("VISQL_MODEL_URL")
        if url:
            name = os.environ.get("VISQL_MODEL", MODEL_REPO)
            manager.model = Model(
                url,
                name,
                os.environ.get("VISQL_MODEL_LABEL", name),
                os.environ.get("VISQL_MODEL_API_KEY", "EMPTY"),
            )
            manager.api = {
                "url": url,
                "name": name,
                "label": os.environ.get("VISQL_MODEL_LABEL", ""),
                "key": os.environ.get("VISQL_MODEL_API_KEY", ""),
            }
        else:
            manager.use_local(initial)
        yield manager
    finally:
        manager.close()


def valid_history(history) -> bool:
    """At most 12 turns of {role, text[, sql, preview]} strings of bounded length."""
    if not isinstance(history, list) or len(history) > 12:
        return False
    for turn in history:
        if not isinstance(turn, dict) or turn.get("role") not in ("user", "assistant"):
            return False
        for key, limit in (("text", 2_000), ("sql", 2_000), ("preview", 1_500)):
            value = turn.get(key, "")
            if not isinstance(value, str) or len(value) > limit:
                return False
        if not turn.get("text"):
            return False
    return True


class Server(ThreadingHTTPServer):
    def __init__(self, port: int, models: ModelManager):
        super().__init__((ADDRESS, port), Handler)
        self.models = models
        bound_port = self.server_address[1]
        self.hosts = {f"{hostname}:{bound_port}" for hostname in (ADDRESS, "localhost")}


class Handler(BaseHTTPRequestHandler):
    server: Server

    def respond(self, code: int, body: bytes, media_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-ViSQL-Version", ui_version())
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
        if path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
        elif path in ASSETS:
            filename, media_type = ASSETS[path]
            self.respond(HTTPStatus.OK, (STATIC / filename).read_bytes(), media_type)
        elif path == "/api/config":
            self.json(config(self.server.models.model))
        elif path == "/api/models":
            self.json(self.server.models.describe())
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

    def read_query(self, max_length: int = 16_384) -> dict | None:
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
            if not 0 < length <= max_length:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except (ValueError, TimeoutError):
            self.json({"error": "Yêu cầu không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return None
        return payload

    def switch_model(self, payload: dict) -> None:
        manager = self.server.models
        source = payload.get("source")
        text = {key: payload.get(key, "") for key in ("url", "name", "label", "key")}
        if source != "api" and source not in LOCAL_MODELS:
            self.json({"error": "Mô hình không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return
        if not all(isinstance(value, str) and len(value) <= 2_048 for value in text.values()):
            self.json({"error": "Thông tin endpoint không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return
        text = {key: value.strip() for key, value in text.items()}
        if source == "api":
            scheme = urlsplit(text["url"]).scheme
            if scheme not in ("http", "https") or not urlsplit(text["url"]).netloc:
                self.json(
                    {"error": "URL cần bắt đầu bằng http:// hoặc https://."}, HTTPStatus.BAD_REQUEST
                )
                return
            if not text["name"]:
                self.json({"error": "Hãy nhập tên mô hình."}, HTTPStatus.BAD_REQUEST)
                return
        if not manager.switching.acquire(blocking=False):
            self.json({"error": "Đang đổi mô hình, hãy đợi."}, HTTPStatus.CONFLICT)
            return
        current = manager.model
        try:
            if current and not current.lock.acquire(blocking=False):
                self.json({"error": "Mô hình đang xử lý một truy vấn."}, HTTPStatus.CONFLICT)
                return
            try:
                if source == "api":
                    manager.use_api(text["url"], text["name"], text["label"], text["key"])
                elif source != getattr(current, "source", None):
                    manager.use_local(source)
            finally:
                if current:
                    current.lock.release()
        except (RuntimeError, ValueError, OSError) as error:
            self.json({"error": str(error)}, HTTPStatus.BAD_GATEWAY)
        else:
            self.json(manager.describe())
        finally:
            manager.switching.release()

    def chat(self, payload: dict) -> None:
        """User page: route a message to the SQL pipeline or answer it from the conversation."""
        name, message = payload.get("database"), payload.get("message")
        evidence, force, history = (
            payload.get("evidence", ""),
            payload.get("force"),
            payload.get("history", []),
        )
        database = DATABASES.get(name) if isinstance(name, str) else None
        if not database or not database.path.is_file():
            self.json({"error": "Hãy chọn cơ sở dữ liệu có sẵn."}, HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(message, str) or not 0 < len(message.strip()) <= MAX_QUESTION:
            self.json(
                {"error": f"Tin nhắn cần từ 1 đến {MAX_QUESTION:,} ký tự."}, HTTPStatus.BAD_REQUEST
            )
            return
        if (
            not isinstance(evidence, str)
            or len(evidence) > MAX_EVIDENCE
            or force
            not in (
                None,
                "sql",
                "chat",
            )
        ):
            self.json({"error": "Yêu cầu không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return
        if not valid_history(history):
            self.json({"error": "Lịch sử chat không hợp lệ."}, HTTPStatus.BAD_REQUEST)
            return
        model = self.server.models.model
        if not model.lock.acquire(blocking=False):
            self.json({"error": "Mô hình đang xử lý một tin nhắn khác."}, HTTPStatus.CONFLICT)
            return
        message, evidence = message.strip(), evidence.strip()
        try:
            if force == "chat":
                decision = {"intent": "chat", "question": message}
            else:
                decision = route(model, database, history, message)
                if force == "sql":
                    decision["intent"] = "sql"
            if decision["intent"] == "chat":
                self.json(
                    {"intent": "chat", "reply": chat_reply(model, database, history, message)}
                )
                return
            question = decision["question"]
            result = run_question(
                database, question, evidence, DEFAULT_MODE, descriptions() is not None, model
            )
            result["answer"] = write_answer(model, question, evidence, result["final"])
            self.json(result | {"intent": "sql", "standalone": question})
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
            self.json({"error": "Không xử lý được tin nhắn này."}, HTTPStatus.INTERNAL_SERVER_ERROR)
        finally:
            model.lock.release()

    def do_POST(self) -> None:
        if not self.valid_host():
            return
        path = urlsplit(self.path).path
        if path not in ("/api/query", "/api/model", "/api/chat"):
            self.json({"error": "Không tìm thấy API."}, HTTPStatus.NOT_FOUND)
            return
        self.connection.settimeout(15)
        payload = self.read_query(65_536 if path == "/api/chat" else 16_384)
        if payload is None:
            return
        if path == "/api/chat":
            self.chat(payload)
            return
        if path == "/api/model":
            self.switch_model(payload)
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
        model = self.server.models.model
        if not model.lock.acquire(blocking=False):
            self.json({"error": "Mô hình đang xử lý một truy vấn khác."}, HTTPStatus.CONFLICT)
            return
        try:
            result = run_question(
                database, question.strip(), evidence.strip(), mode, use_descriptions, model
            )
            if payload.get("answer") is True:
                result["answer"] = write_answer(
                    model, question.strip(), evidence.strip(), result["final"]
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
    parser.add_argument(
        "--model",
        choices=LOCAL_MODELS,
        default=DEFAULT_LOCAL_MODEL,
        help="MLX model to open first (ignored when VISQL_MODEL_URL is set)",
    )
    args = parser.parse_args()
    try:
        with model_manager(args.model) as models, Server(args.port, models) as server:
            print(f"ViSQL web app · http://{ADDRESS}:{server.server_address[1]}", flush=True)
            server.serve_forever(poll_interval=0.25)
    except (OSError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
