"""Localhost-only HTTP server for the interactive AI Threat Intelligence demo."""

from __future__ import annotations

import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from mortgage_threat_intel.demo.guards import run_guard_probe
from mortgage_threat_intel.demo.loader import default_repo_root, load_demo_bundle
from mortgage_threat_intel.demo.render import render_demo_html
from mortgage_threat_intel.demo.workbench import (
    run_live_stress_sweep,
    run_pipeline_stage,
    score_synthetic_record,
    validate_intake_csv,
)

MAX_JSON_BODY_BYTES = 256 * 1024


def _make_handler(repo_root: Path) -> type[BaseHTTPRequestHandler]:
    class DemoHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep terminal tidy during presentations.
            return

        def _send_bytes(self, status: HTTPStatus, content_type: str, data: bytes) -> None:
            self.send_response(int(status))
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, indent=2).encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", body)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            if length > MAX_JSON_BODY_BYTES:
                raise ValueError(f"Request body too large ({length} bytes)")
            raw = self.rfile.read(length)
            if not raw:
                return {}
            parsed = json.loads(raw.decode("utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError("JSON body must be an object")
            return parsed

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                bundle = load_demo_bundle(repo_root)
                html = render_demo_html(bundle, live_mode=True, repo_root=repo_root)
                self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html.encode("utf-8"))
                return
            if parsed.path == "/api/bundle":
                bundle = load_demo_bundle(repo_root)
                self._send_json(HTTPStatus.OK, bundle)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown path: {parsed.path}"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            prefix = "/api/probe/"
            if parsed.path.startswith(prefix):
                probe_id = unquote(parsed.path[len(prefix) :]).strip("/")
                try:
                    result = run_guard_probe(probe_id, repo_root=repo_root)
                    self._send_json(HTTPStatus.OK, result)
                except KeyError as exc:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                except Exception as exc:
                    self._send_json(
                        HTTPStatus.INTERNAL_SERVER_ERROR,
                        {
                            "probe_id": probe_id,
                            "status": "ERROR",
                            "verdict": str(exc),
                            "lines": [f"[ERROR] {exc}"],
                            "elapsed_ms": 0.0,
                        },
                    )
                return

            try:
                body = self._read_json_body()
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            if parsed.path == "/api/sandbox/score":
                try:
                    res = score_synthetic_record(body, repo_root=repo_root)
                    self._send_json(HTTPStatus.OK, res)
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return

            if parsed.path == "/api/pipeline/run":
                stage = str(body.get("stage", "")).strip()
                try:
                    res = run_pipeline_stage(stage, repo_root=repo_root)
                    self._send_json(HTTPStatus.OK, res)
                except KeyError as exc:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                except Exception as exc:
                    self._send_json(
                        HTTPStatus.INTERNAL_SERVER_ERROR,
                        {"stage": stage, "status": "ERROR", "lines": [f"[ERROR] {exc}"]},
                    )
                return

            if parsed.path == "/api/intake/validate":
                try:
                    res = validate_intake_csv(str(body.get("csv", "")), repo_root=repo_root)
                    self._send_json(HTTPStatus.OK, res)
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return

            if parsed.path == "/api/stress/sweep":
                try:
                    res = run_live_stress_sweep(body, repo_root=repo_root)
                    self._send_json(HTTPStatus.OK, res)
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown POST path: {parsed.path}"})

    return DemoHandler


def serve_demo(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    repo_root: Path | None = None,
) -> None:
    """Serve the interactive demo locally on 127.0.0.1."""
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError("Demo server binds to localhost (127.0.0.1) only for safety.")
    root = (repo_root or default_repo_root()).resolve()
    server = ThreadingHTTPServer((host, port), _make_handler(root))
    url = f"http://{host}:{port}/"
    print(f"AI Threat Intelligence interactive demo running at {url}")
    print("  Boundary: Offline HMDA research proxy (NOT Desktop Underwriter).")
    print(
        "  Includes: 9-Step Walkthrough + Live Product Workbench (Sandbox, Pipeline, Intake/Stress)."
    )
    print("  Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDemo server stopped.")
    finally:
        server.server_close()
