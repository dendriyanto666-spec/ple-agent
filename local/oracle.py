"""A local stand-in for the metered L1 oracle that frontier tasks ship.

`data-center-site-model` and its siblings hand the agent one feedback channel:
`python3 oracle_client.py submission/model.ifc`, which POSTs the model to
`http://172.17.0.1:18200/check` — the Docker host, i.e. the verifier image that
this VM does not have. Without it the agent designs blind and the task scores
zero for reasons that have nothing to do with the model: dev12-dev17 shipped a
schema-valid IFC with seven buildings and lost to a single road/building
crossing it was never told about.

This module serves the same protocol on 127.0.0.1 for the duration of one run:

  * the same 20-call budget, and the same HTTP 429 after it;
  * only the diagnostics the task documents — verdict, failing layer, failing
    constraint ids, failing item tokens — never a margin, a distance, a
    constraint fraction or the objective;
  * the verdict comes from the task's own `tests/evaluator`, the same code the
    final grade runs, so the feedback is the real L1 layer, not an imitation.

It is dev-side parity, not a new capability: the real container gives the agent
exactly this channel, and the harness never reads the result itself.
"""

import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

URL = "http://172.17.0.1:18200/check"
MAX_CALLS = 20
GATE_VERDICTS = ("IFC_INVALID", "EXTRACTION_FAILED")


def l1(metrics: dict) -> dict:
    """The documented L1 payload of one oracle answer, and nothing more.

    Args:
      metrics: What the task's evaluator wrote to `metrics.json`.

    Returns:
      A dict with `verdict`, plus `layer` and `failed` once the model extracts,
      or `items` while it fails an IFC gate.
    """
    verdict = metrics.get("verdict") or metrics.get("exec_status") or "UNKNOWN"
    report = metrics.get("report") or {}
    layers = report.get("layers") or {}
    out = {"verdict": verdict}
    if verdict in GATE_VERDICTS:
        items = [e.get("check") for e in report.get("errors") or [] if e.get("check")]
        for name, layer in layers.items():
            if isinstance(layer, dict) and not layer.get("pass", True):
                items += [e.get("check") for e in layer.get("errors") or []
                          if e.get("check")]
        if items:
            out["items"] = items
        return out
    failing = [name for name, layer in layers.items()
               if isinstance(layer, dict) and not layer.get("pass", True)]
    failed = []
    for name in failing:
        failed += [e.get("check") for e in layers[name].get("errors") or []
                   if e.get("check")]
    failed += [c for c in metrics.get("failed_constraints") or [] if c]
    failed = list(dict.fromkeys(failed))  # layer errors and the constraint list overlap
    if failing:
        out["layer"] = failing[0]
    if failed:
        out["failed"] = failed
    return out


class _Server(ThreadingHTTPServer):
    """Rebindable, so a run can follow a restart without a stale socket in the way."""

    allow_reuse_address = True
    daemon_threads = True


class Budget:
    """The task's call budget, counted in a file so a restart cannot refill it."""

    def __init__(self, path: Path, limit: int = MAX_CALLS):
        self.path = path
        self.limit = limit
        self.lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(json.dumps({"calls": 0}))

    def take(self) -> int | None:
        """Reserves one call. Returns its number, or None once spent."""
        with self.lock:
            state = json.loads(self.path.read_text())
            if state["calls"] >= self.limit:
                return None
            state["calls"] += 1
            self.path.write_text(json.dumps(state))
            return state["calls"]


def world(workdir: Path, raw: bytes, dest: str) -> Path:
    """A per-call world: the task's files by symlink, the candidate by content.

    Args:
      workdir: The agent's own world (read only here).
      raw: The model file the client uploaded.
      dest: Where the task's evaluator expects the candidate, e.g.
        `submission/model.ifc`.

    Returns:
      The scratch world the evaluator is run against.
    """
    import tempfile

    box = Path(tempfile.mkdtemp(prefix="oracle-"))
    for entry in workdir.iterdir():
        if entry.name == dest.split("/")[0]:
            continue
        (box / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
    (box / dest).parent.mkdir(parents=True, exist_ok=True)
    (box / dest).write_bytes(raw)
    return box


def wire(files_root: Path, workdir: Path, run_dir: Path, grade, port: int = 18200,
         dest: str = "submission/model.ifc", limit: int = MAX_CALLS, log=str):
    """Serves the oracle for one run and points the task's client at it.

    Args:
      files_root: The run's world tree (the task's client lives somewhere in it).
      workdir: The world the agent works in.
      run_dir: The run directory; answers and the budget are recorded here.
      grade: `grade(workdir, out_dir) -> metrics`, the task's own evaluator.
      port: Port to serve on (the client is rewritten to 127.0.0.1:<port>).
      dest: Candidate path inside the world.
      limit: Calls allowed, the task's documented budget.
      log: Callable for one line of harness log.

    Returns:
      The running server, or None when the task ships no oracle client.
    """
    clients = [p for p in files_root.rglob("oracle_client.py") if p.is_file()]
    if not clients:
        return None
    budget = Budget(run_dir / "oracle-calls.json", limit)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # the harness log is the record
            pass

        def answer(self, code: int, payload: dict):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(size))
                raw = base64.b64decode(req["ifc_b64"])
            except Exception as exc:  # a malformed call is not a spent call
                self.answer(400, {"error": f"bad request: {exc}"})
                return
            call = budget.take()
            if call is None:
                log(f"oracle: call refused, budget of {limit} spent")
                self.answer(429, {"error": "budget exhausted"})
                return
            out = run_dir / "oracle" / f"call-{call:02d}"
            out.mkdir(parents=True, exist_ok=True)
            box = world(workdir, raw, dest)
            metrics = grade(box, out)
            payload = l1(metrics)
            (out / "answer.json").write_text(json.dumps(payload, indent=2))
            log(f"oracle: call {call}/{limit} -> {payload.get('verdict')}")
            self.answer(200, payload)

    server = _Server(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for client in clients:
        text = client.read_text(encoding="utf-8")
        if URL in text:
            client.write_text(text.replace(URL, f"http://127.0.0.1:{port}/check"),
                              encoding="utf-8")
    log(f"oracle: serving {len(clients)} client(s) on 127.0.0.1:{port}, {limit} calls")
    return server
