"""Run: python3 -m unittest discover tests"""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "plugins/tickets/skills/next/scripts/ready_tickets.py")
FIX = os.path.join(ROOT, "tests/fixtures")


def run(*args, cwd=None, env=None):
    e = {k: v for k, v in os.environ.items() if k != "TICKETS_DIR"}
    e.update(env or {})
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], cwd=cwd or ROOT,
                          env=e, capture_output=True, text=True)


def data(*args, **kw):
    p = run("--json", *args, **kw)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


class T(unittest.TestCase):
    def test_ranking(self):
        d = data("--dir", os.path.join(FIX, "Tickets"))
        ids = [t["id"] for t in d["tickets"]]
        self.assertEqual(d["total"], 7)          # not-a-ticket.md is skipped
        self.assertEqual(d["not_closed"], 6)     # "Done" counts as closed
        self.assertNotIn("t-done", ids)
        self.assertEqual(ids[0], "t-active")     # in progress + P1 parent
        self.assertEqual(ids[1], "t-unblocker")  # unblocks t-blocked
        by = {t["id"]: t for t in d["tickets"]}
        self.assertFalse(by["t-blocked"]["ready"])
        self.assertEqual(by["t-blocked"]["blocked_by"], ["t-unblocker"])
        self.assertFalse(by["t-missing-dep"]["ready"])
        self.assertLess(ids.index("t-idea"), ids.index("epic-1"))
        self.assertEqual(by["t-idea"]["machine"], "laptop")

    def test_discovery_walks_up(self):
        sub = os.path.join(FIX, "Tickets")  # parent of fixtures has Tickets/
        d = data(cwd=os.path.join(FIX))
        self.assertEqual(os.path.realpath(d["dir"]), os.path.realpath(sub))

    def test_env_var(self):
        d = data(cwd=tempfile.gettempdir(), env={"TICKETS_DIR": os.path.join(FIX, "Tickets")})
        self.assertEqual(d["total"], 7)

    def test_custom_done_statuses(self):
        d = data("--dir", os.path.join(FIX, "Tickets"), env={"TICKETS_DONE_STATUSES": "closed"})
        self.assertIn("t-done", [t["id"] for t in d["tickets"]])

    def test_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = run(cwd=tmp)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("No tickets folder", p.stderr)

    def test_ready_and_limit(self):
        d = data("--dir", os.path.join(FIX, "Tickets"), "--ready", "--limit", "2")
        self.assertEqual(len(d["tickets"]), 2)
        self.assertTrue(all(t["ready"] for t in d["tickets"]))


if __name__ == "__main__":
    unittest.main()
