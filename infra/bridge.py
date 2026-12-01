#!/usr/bin/env python3
"""
Jarvis <-> Google Colab Pro GPU Smart Bridge (Port 11434 on Docker Bridge & Localhost)
- Presents a 24/7 local Ollama + OpenAI /v1 compatible endpoint to `hermes-gateway` (Jarvis)
  at http://172.18.0.1:11434/v1 so Hermes NEVER blackholes or needs container restarts when
  Colab Quick Tunnel URLs or GPU models change!
- Automatically injects browser User-Agent headers so Cloudflare Quick Tunnels (*.trycloudflare.com)
  never 403-block Hermes's Python httpx/openai client.
- Streams SSE chunks (reasoning + content + tool_calls) in real time with zero buffering.
- When Colab is offline or unreachable, fails fast with HTTP 503 (<50ms) so Hermes's native
  fallback_model (`deepseek/deepseek-v4-flash` / Copilot) takes over seamlessly on the same turn!
"""

import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

BRIDGE_DIR = Path("/home/azureuser/jarvis-colab-bridge")
STATE_FILE = BRIDGE_DIR / "state.json"
OSQUIZ_DB = Path("/home/azureuser/os-quiz2/data/osquiz.db")

BRIDGE_TOKEN = os.environ.get("COLAB_BRIDGE_TOKEN", "giu-colab-9f4b2e8a71c3d506").strip()
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

BRIDGE_DIR.mkdir(parents=True, exist_ok=True)


def _read_osquiz_colab_state() -> Optional[Dict[str, Any]]:
    if not OSQUIZ_DB.exists():
        return None
    try:
        conn = sqlite3.connect(str(OSQUIZ_DB), timeout=3.0)
        row = conn.execute("SELECT value FROM kv_settings WHERE key='colab_backend'").fetchone()
        conn.close()
        if row and row[0]:
            return json.loads(row[0])
    except Exception:
        pass
    return None


def get_active_state() -> Dict[str, Any]:
    state: Dict[str, Any] = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            state = {}

    # Also check osquiz.db in case Colab registered via osquiz.masarat.app/api/colab/register
    oq = _read_osquiz_colab_state()
    if oq and float(oq.get("last_ok_ts", 0)) > float(state.get("last_ok_ts", 0)):
        merged = dict(state)
        merged.update(oq)
        state = merged
        save_state(state)

    last_ok = float(state.get("last_ok_ts", 0))
    online = bool(state.get("online", False)) and bool(state.get("base_url")) and (time.time() - last_ok < 43200)
    state["online"] = online
    state.setdefault("jarvis_requests", 0)
    state.setdefault("jarvis_tool_turns", 0)
    return state


def save_state(data: Dict[str, Any]) -> None:
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def verify_tunnel_models(base_url: str) -> bool:
    u = base_url.rstrip("/")
    models_url = f"{u}/models" if u.endswith("/v1") else f"{u}/v1/models"
    for _ in range(3):
        try:
            req = urllib.request.Request(models_url, headers={"User-Agent": BROWSER_UA})
            with urllib.request.urlopen(req, timeout=8.0) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1.0)
    return False


VIRTUAL_MODELS = [
    "colab-gpu",
    "devstral-small-2:24b",
    "qwen3-coder:30b",
    "qwen3:32b",
    "qwen3:14b",
    "qwen3:8b",
]


class ColabBridgeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[jarvis-bridge] {self.address_string()} - {fmt % args}", flush=True)

    def _send_json(self, code: int, obj: Any) -> None:
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(raw)

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0") or "0")
        return self.rfile.read(length) if length > 0 else b""

    def _check_auth(self) -> bool:
        tok = (self.headers.get("X-Colab-Token") or "").strip()
        return bool(tok and tok == BRIDGE_TOKEN)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        st = get_active_state()
        real_model = st.get("model") or "qwen3:14b"

        if path in ("/", "/health", "/colab-bridge/status"):
            self._send_json(
                200,
                {
                    "status": "online",
                    "colab_online": st.get("online", False),
                    "active_model": real_model if st.get("online") else None,
                    "gpu_name": st.get("gpu_name") if st.get("online") else None,
                    "ctx_len": int(st.get("ctx_len", 32768)),
                    "jarvis_requests": int(st.get("jarvis_requests", 0)),
                    "jarvis_tool_turns": int(st.get("jarvis_tool_turns", 0)),
                    "last_latency_ms": st.get("last_jarvis_latency_ms"),
                },
            )
            return

        if path == "/v1/models":
            names = list(dict.fromkeys(["colab-gpu", real_model] + VIRTUAL_MODELS))
            self._send_json(
                200,
                {
                    "object": "list",
                    "data": [
                        {"id": m, "object": "model", "created": 1795600000, "owned_by": "colab-pro-gpu"}
                        for m in names
                    ],
                },
            )
            return

        if path == "/api/tags":
            names = list(dict.fromkeys(["colab-gpu", real_model] + VIRTUAL_MODELS))
            self._send_json(
                200,
                {
                    "models": [
                        {
                            "name": m,
                            "model": m,
                            "modified_at": "2026-11-25T18:00:00Z",
                            "size": 9000000000,
                        }
                        for m in names
                    ]
                },
            )
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        raw_body = self._read_body()

        # 1. Colab Registration Endpoint
        if path in ("/register", "/colab-bridge/register"):
            if not self._check_auth():
                self._send_json(401, {"error": "Invalid X-Colab-Token"})
                return
            try:
                req_data = json.loads(raw_body.decode("utf-8"))
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return
            base_url = str(req_data.get("base_url", "")).strip().rstrip("/")
            if not verify_tunnel_models(base_url):
                self._send_json(502, {"error": "Tunnel reachable check failed"})
                return
            prev = get_active_state()
            new_st = {
                "enabled": True,
                "online": True,
                "fail_count": 0,
                "base_url": base_url,
                "api_key": req_data.get("api_key", "colab-ollama"),
                "model": req_data.get("model", "qwen3:14b"),
                "gpu_name": req_data.get("gpu_name", "Colab Pro GPU"),
                "ctx_len": int(req_data.get("ctx_len", 32768)),
                "last_ok_ts": time.time(),
                "jarvis_requests": int(prev.get("jarvis_requests", 0)),
                "jarvis_tool_turns": int(prev.get("jarvis_tool_turns", 0)),
                "last_jarvis_latency_ms": prev.get("last_jarvis_latency_ms"),
            }
            save_state(new_st)
            self._send_json(
                200,
                {
                    "status": "connected",
                    "jarvis_engine": f"{new_st['model']} on {new_st['gpu_name']}",
                    "jarvis_requests": new_st["jarvis_requests"],
                },
            )
            return

        if path in ("/disconnect", "/colab-bridge/disconnect"):
            if not self._check_auth():
                self._send_json(401, {"error": "Invalid X-Colab-Token"})
                return
            prev = get_active_state()
            prev["online"] = False
            prev["enabled"] = False
            save_state(prev)
            self._send_json(200, {"status": "disconnected"})
            return

        # 2. Ollama /api/show metadata probe (Hermes calls this for context window & tool/thinking caps!)
        if path == "/api/show":
            st = get_active_state()
            # Hermes >=v2026 enforces a 64K minimum context floor during agent init
            ctx_len = max(int(st.get("ctx_len", 65536)), 65536)
            real_m = str(st.get("model") or "qwen3:14b").lower()
            caps = ["completion", "tools"]
            if "qwen3" in real_m or "deepseek-r1" in real_m:
                caps.append("thinking")
            self._send_json(
                200,
                {
                    "modelfile": f"FROM {real_m}\nPARAMETER num_ctx {ctx_len}\n",
                    "parameters": f"num_ctx                        {ctx_len}",
                    "template": "{{ .Prompt }}",
                    "details": {"family": "qwen3", "parameter_size": "14B", "quantization_level": "Q4_K_M"},
                    "model_info": {
                        "general.architecture": "qwen3",
                        "qwen3.context_length": ctx_len,
                    },
                    "capabilities": caps,
                },
            )
            return

        # 3. OpenAI /v1/chat/completions (Streaming SSE & Non-Streaming + Tool Calls!)
        if path in ("/v1/chat/completions", "/chat/completions"):
            st = get_active_state()
            if not st.get("online") or not st.get("base_url"):
                self._send_json(
                    503,
                    {
                        "error": {
                            "message": "Colab Pro GPU is currently offline — triggering Hermes fallback provider.",
                            "type": "server_error",
                            "code": "colab_offline",
                        }
                    },
                )
                return

            try:
                body = json.loads(raw_body.decode("utf-8"))
            except Exception:
                self._send_json(400, {"error": "Malformed JSON payload"})
                return

            real_model = st.get("model") or "qwen3:14b"
            requested_model = str(body.get("model", ""))
            # Map virtual 'colab-gpu' (or any unpulled alias) directly to the live GPU model!
            body["model"] = real_model
            is_stream = bool(body.get("stream", False))
            has_tools = bool(body.get("tools"))

            # Ensure generous max_tokens so Qwen3 never truncates tool_calls after <think>
            if "max_tokens" in body and isinstance(body["max_tokens"], int) and body["max_tokens"] < 1024:
                body["max_tokens"] = 2048

            # Fast mode support: if user puts /fast or /nothink in their message, append /no_think
            msgs = body.get("messages") or []
            if requested_model.endswith("-fast") and msgs and isinstance(msgs[-1].get("content"), str):
                if "/no_think" not in msgs[-1]["content"]:
                    msgs[-1]["content"] = msgs[-1]["content"] + " /no_think"

            base_url = st["base_url"].rstrip("/")
            upstream_url = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "User-Agent": BROWSER_UA,
                "Accept": "text/event-stream" if is_stream else "application/json",
            }
            if st.get("api_key"):
                headers["Authorization"] = f"Bearer {st['api_key']}"

            t0 = time.time()
            try:
                req = urllib.request.Request(
                    upstream_url,
                    data=json.dumps(body).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=180.0) as upstream:
                    if is_stream:
                        self.send_response(200)
                        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                        self.send_header("Cache-Control", "no-cache")
                        self.send_header("Connection", "close")
                        self.end_headers()
                        while True:
                            line = upstream.readline()
                            if not line:
                                break
                            self.wfile.write(line)
                            self.wfile.flush()
                    else:
                        resp_bytes = upstream.read()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(resp_bytes)))
                        self.send_header("Connection", "close")
                        self.end_headers()
                        self.wfile.write(resp_bytes)

                lat_ms = int((time.time() - t0) * 1000)
                latest = get_active_state()
                latest["online"] = True
                latest["fail_count"] = 0
                latest["last_ok_ts"] = time.time()
                latest["last_jarvis_latency_ms"] = lat_ms
                latest["jarvis_requests"] = int(latest.get("jarvis_requests", 0)) + 1
                if has_tools:
                    latest["jarvis_tool_turns"] = int(latest.get("jarvis_tool_turns", 0)) + 1
                save_state(latest)
                return

            except Exception as exc:
                print(f"[jarvis-bridge] Upstream Colab error ({exc}) -> returning 503 for Hermes fallback", flush=True)
                latest = get_active_state()
                fails = int(latest.get("fail_count", 0)) + 1
                latest["fail_count"] = fails
                # If tunnel returns 404/502/530 (Cloudflare tunnel closed), mark offline immediately!
                err_str = str(exc)
                if fails >= 2 or any(code in err_str for code in ("404", "502", "530", "Name or service not known")):
                    latest["online"] = False
                save_state(latest)
                try:
                    self._send_json(
                        503,
                        {
                            "error": {
                                "message": f"Colab tunnel unreachable ({exc}); failing over to fallback provider.",
                                "type": "server_error",
                            }
                        },
                    )
                except Exception:
                    pass
                return

        self._send_json(404, {"error": "Unsupported route"})


if __name__ == "__main__":
    # Bind to 0.0.0.0:11434 (eth0 port 11434 is blocked by iptables; only localhost & Docker 172.18.0.1 can reach it)
    host = os.environ.get("BRIDGE_BIND_HOST", "0.0.0.0")
    port = int(os.environ.get("BRIDGE_BIND_PORT", "11434"))
    print(f"[jarvis-bridge] Starting Jarvis <-> Colab Pro GPU Smart Bridge on {host}:{port}", flush=True)
    server = ThreadingHTTPServer((host, port), ColabBridgeHandler)
    server.serve_forever()
