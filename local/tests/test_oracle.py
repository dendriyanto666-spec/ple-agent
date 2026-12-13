"""Offline tests for local/oracle.py, the loopback stand-in for a task's oracle."""

import base64
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import oracle  # noqa: E402


def metrics(**kw):
    base = {"combined_score": 0.0, "verdict": "GEOMETRY_INVALID",
            "report": {"layers": {}}}
    base.update(kw)
    return base


class L1Test(unittest.TestCase):
    def test_gate_verdict_reports_items_only(self):
        m = metrics(verdict="EXTRACTION_FAILED",
                    report={"layers": {"extraction": {"pass": False, "errors": [
                        {"check": "file:no_buildings"}]}}})
        out = oracle.l1(m)
        self.assertEqual(out, {"verdict": "EXTRACTION_FAILED",
                               "items": ["file:no_buildings"]})

    def test_geometry_verdict_reports_layer_and_ids(self):
        m = metrics(report={"layers": {"schema": {"pass": True},
                                       "geometry": {"pass": False, "errors": [
                                           {"check": "c_road_clear"}]}}},
                    failed_constraints=["c_far", "c_road_clear"])
        out = oracle.l1(m)
        self.assertEqual(out["verdict"], "GEOMETRY_INVALID")
        self.assertEqual(out["layer"], "geometry")
        self.assertEqual(out["failed"], ["c_road_clear", "c_far"])

    def test_never_leaks_scores_margins_or_fractions(self):
        m = metrics(verdict="FEASIBLE", combined_score=0.87,
                    constraint_fraction=0.91, margins_m={"far": 42.0},
                    report={"layers": {"checks": {"pass": True}}})
        out = oracle.l1(m)
        for banned in ("combined_score", "constraint_fraction", "margins_m",
                       "score"):
            self.assertNotIn(banned, out)

    def test_unknown_metrics_still_answer(self):
        self.assertEqual(oracle.l1({"exec_status": "ERR_GRADE"})["verdict"],
                         "ERR_GRADE")


class BudgetTest(unittest.TestCase):
    def test_twenty_calls_then_none_and_persists(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "calls.json"
            b = oracle.Budget(path)
            self.assertEqual([b.take() for _ in range(3)], [1, 2, 3])
            again = oracle.Budget(path)  # a restart must not refill the budget
            self.assertEqual(again.take(), 4)

    def test_limit_is_enforced(self):
        with tempfile.TemporaryDirectory() as d:
            b = oracle.Budget(Path(d) / "c.json", limit=2)
            self.assertEqual(b.take(), 1)
            self.assertEqual(b.take(), 2)
            self.assertIsNone(b.take())


class WorldTest(unittest.TestCase):
    def test_task_files_linked_and_candidate_written(self):
        with tempfile.TemporaryDirectory() as d:
            wd = Path(d) / "world"
            (wd / "docs").mkdir(parents=True)
            (wd / "docs" / "ifc_contract.md").write_text("units")
            (wd / "submission").mkdir()
            (wd / "submission" / "model.ifc").write_text("old")
            box = oracle.world(wd, b"new ifc", "submission/model.ifc")
            self.assertEqual((box / "submission" / "model.ifc").read_bytes(), b"new ifc")
            self.assertEqual((box / "docs" / "ifc_contract.md").read_text(), "units")
            # the agent's own submission is not reused
            self.assertFalse((box / "submission").is_symlink())


class WireTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.wd = root / "world"
        (self.wd / "submission").mkdir(parents=True)
        (self.wd / "Task.md").write_text("task")
        (self.wd / "oracle_client.py").write_text(
            f'URL = "{oracle.URL}"\n')
        self.root = root
        self.lines = []
        self.graded = []

        def grade(box, out):
            self.graded.append((box / "submission" / "model.ifc").read_bytes())
            out.mkdir(parents=True, exist_ok=True)
            return metrics(report={"layers": {"geometry": {"pass": False,
                                  "errors": [{"check": "c_road_clear"}]}}})

        self.srv = oracle.wire(self.wd, self.wd, root / "run", grade, port=18399,
                               limit=2, log=self.lines.append)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def post(self, raw=b"ifc", path="/check"):
        body = json.dumps({"instance": "x",
                           "ifc_b64": base64.b64encode(raw).decode()}).encode()
        req = urllib.request.Request(f"http://127.0.0.1:18399{path}", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())

    def test_client_rewritten_and_answers_served(self):
        self.assertIn("127.0.0.1:18399", (self.wd / "oracle_client.py").read_text())
        status, payload = self.post()
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"verdict": "GEOMETRY_INVALID", "layer": "geometry",
                                  "failed": ["c_road_clear"]})
        self.assertEqual(self.graded, [b"ifc"])
        self.assertTrue((self.root / "run" / "oracle" / "call-01" /
                         "answer.json").is_file())

    def test_budget_is_enforced_with_429(self):
        self.post()
        self.post()
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post()
        self.assertEqual(ctx.exception.code, 429)
        self.assertEqual(len(self.graded), 2)

    def test_no_client_means_no_server(self):
        empty = Path(self.tmp.name) / "bare"
        empty.mkdir()
        self.assertIsNone(oracle.wire(empty, empty, self.root / "r2", lambda a, b: {},
                                      port=18398))


if __name__ == "__main__":
    unittest.main()
