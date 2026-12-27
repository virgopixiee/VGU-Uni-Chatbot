"""No network or inference. Exercise durable attempt accounting."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import local_pilot as pilot


class PilotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.o = SimpleNamespace(
            out=Path(temp.name), limit=4, timeout=2, retries=0, seconds=30, batch=4
        )
        self.q = [dict(id=str(i), question="sample", lang="en") for i in range(4)]
        self.calls = []

    def mock(self, q, history, reserve, row, timeout):
        reserve()
        self.calls.append(q["id"])
        return dict(answer="answer", language="en", sources=[])

    def run_mock(self, fn=None):
        return pilot.execute(self.o, self.q, {"v": 1}, fn or self.mock)

    def test_resume_cache_and_corruption(self):
        self.o.batch = 2
        self.q[2]["after"] = "1"
        self.assertEqual(self.run_mock()["stop"], "batch")
        self.run_mock()
        self.run_mock()
        self.assertEqual(self.calls, list("0123"))
        path = self.o.out / "manifest.json"
        self.assertEqual(len(pilot.read(path)["results"][2]["history"]), 2)
        with self.assertRaises(ValueError):
            pilot.execute(self.o, self.q, {"v": 2}, self.mock)
        path.write_text(path.read_text().replace('"answer"', '"modified"'))
        with self.assertRaises(ValueError):
            self.run_mock()

    def test_interrupted_never_replayed(self):
        def interrupt(*args):
            self.mock(*args)
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.run_mock(interrupt)
        r = self.run_mock()
        self.assertEqual(r["status"]["uncertain"], 1)
        self.assertEqual(r["calls"], 4)
        self.assertEqual(self.calls, list("0123"))

    def test_deadline_and_limits(self):
        self.o.limit = 2
        self.assertEqual(self.run_mock()["calls"], 2)
        self.assertEqual(self.run_mock()["stop"], "call cap")

    def test_retries_stop(self):
        def fail(*args):
            self.mock(*args)
            raise RuntimeError()

        self.o.retries = 1
        self.assertEqual(self.run_mock(fail)["stop"], "consecutive errors")
        self.assertEqual(self.calls, list("001"))

    def test_time_budget_and_timeout(self):
        ticks = [0]

        def late(*args):
            self.mock(*args)
            ticks[0] += 30
            raise TimeoutError

        r = pilot.execute(self.o, self.q, {"v": 1}, late, lambda: ticks[0])
        self.assertEqual(r["stop"], "time cap")
        self.assertEqual(r["calls"], 1)
        self.assertEqual(self.run_mock()["calls"], 1)

    def test_local_addresses_only(self):
        for url in (
            "http://external.invalid:1155",
            "https://localhost:443",
            "http://u@localhost:4444",
        ):
            with self.assertRaises(ValueError):
                pilot.endpoint(url)
