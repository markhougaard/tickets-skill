"""Run: python3 -m unittest discover tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins/tickets/scripts")
NEXT = os.path.join(SCRIPTS, "tk-next")
TRIAGE = os.path.join(SCRIPTS, "tk-triage")
FIX = os.path.join(ROOT, "tests/fixtures")
TDIR = os.path.join(FIX, "Tickets")
NOW = "2026-03-01T00:00:00Z"


def run(script, *args, cwd=None, env=None):
    e = {k: v for k, v in os.environ.items() if not k.startswith("TICKETS_")}
    e.update(env or {})
    return subprocess.run([sys.executable, "-I", script, *args], cwd=cwd or ROOT,
                          env=e, capture_output=True, text=True)


def data(script, *args, **kw):
    p = run(script, "--json", *args, **kw)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


class Next(unittest.TestCase):
    def test_ranking(self):
        d = data(NEXT, "--dir", TDIR, "--all")
        ids = [t["id"] for t in d["tickets"]]
        by = {t["id"]: t for t in d["tickets"]}
        self.assertEqual(d["total"], 14)        # not-a-ticket.md is skipped
        self.assertEqual(d["not_closed"], 12)   # "Done" and "closed" count as closed
        self.assertNotIn("t-done", ids)
        self.assertEqual(ids[:3], ["t-active", "t-stale", "t-unblocker"])
        self.assertEqual(by["t-active"]["parent_priority"], 1)
        self.assertEqual(by["t-blocked"]["blocked_by"], ["t-unblocker"])  # block list parsed
        self.assertFalse(by["t-missing-dep"]["ready"])  # unknown dep blocks, as in tk
        self.assertLess(ids.index("t-idea"), ids.index("epic-2"))

    def test_ready_only_by_default(self):
        d = data(NEXT, "--dir", TDIR)
        self.assertTrue(all(t["ready"] for t in d["tickets"]))
        self.assertEqual(len(d["tickets"]), d["ready"])

    def test_filters(self):
        self.assertEqual([t["id"] for t in data(NEXT, "--dir", TDIR, "-T", "IDEA")["tickets"]],
                         ["t-idea"])
        ids = [t["id"] for t in data(NEXT, "--dir", TDIR, "-m", "server")["tickets"]]
        self.assertNotIn("t-idea", ids)          # machine=laptop excluded
        self.assertIn("t-unblocker", ids)        # no machine: kept
        self.assertEqual(len(data(NEXT, "--dir", TDIR, "-n", "2")["tickets"]), 2)

    def test_discovery_and_env(self):
        d = data(NEXT, cwd=FIX)
        self.assertEqual(os.path.realpath(d["dir"]), os.path.realpath(TDIR))
        d = data(NEXT, cwd=tempfile.gettempdir(), env={"TICKETS_DIR": TDIR})
        self.assertEqual(d["total"], 14)

    def test_dot_tickets_preferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in (".tickets", "Tickets"):
                os.mkdir(os.path.join(tmp, n))
                with open(os.path.join(tmp, n, "x.md"), "w") as f:
                    f.write("---\nid: x\nstatus: open\n---\n# X\n")
            d = data(NEXT, cwd=tmp)
            self.assertTrue(d["dir"].endswith(".tickets"))

    def test_custom_done_statuses(self):
        d = data(NEXT, "--dir", TDIR, "--all", env={"TICKETS_DONE_STATUSES": "closed"})
        self.assertIn("t-done", [t["id"] for t in d["tickets"]])

    def test_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = run(NEXT, cwd=tmp)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("No tickets folder", p.stderr)

    def test_tk_describe(self):
        self.assertTrue(run(NEXT, "--tk-describe").stdout.startswith("tk-plugin:"))
        self.assertTrue(run(TRIAGE, "--tk-describe").stdout.startswith("tk-plugin:"))


class Triage(unittest.TestCase):
    def findings(self, *args):
        d = data(TRIAGE, "--dir", TDIR, "--now", NOW, *args)
        return {(f["check"], tuple(f["ids"])) for f in d["findings"]}

    def test_checks(self):
        f = self.findings()
        expected = {
            ("duplicate", ("dup-a", "dup-b")),
            ("stale", ("t-stale",)),
            ("finished-epic", ("epic-2",)),
            ("missing-dep", ("t-missing-dep",)),
            ("missing-parent", ("cyc-1",)),
            ("cycle", ("cyc-1", "cyc-2")),
            ("closed-blocker", ("c-closed", "dup-a")),
            ("tk-format", ("t-blocked",)),
            ("no-acceptance", ("t-active",)),
        }
        self.assertTrue(expected <= f, expected - f)
        self.assertNotIn(("no-acceptance", ("epic-1",)), f)   # epics are exempt
        self.assertNotIn(("stale", ("t-active",)), f)          # no created/notes: unknown age

    def test_only_and_stale_days(self):
        f = self.findings("--only", "stale", "--stale-days", "100")
        self.assertEqual(f, set())
        f = self.findings("--only", "stale,cycle")
        self.assertEqual({c for c, _ in f}, {"stale", "cycle"})


@unittest.skipUnless(shutil.which("tk"), "tk not installed")
class TkPlugin(unittest.TestCase):
    """`tk next` / `tk triage` dispatch to the scripts once they're on PATH."""

    def test_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            binp = os.path.join(tmp, "bin")
            p = subprocess.run([os.path.join(SCRIPTS, "install-tk-plugins"), binp],
                               capture_output=True, text=True,
                               env=dict(os.environ, XDG_DATA_HOME=os.path.join(tmp, "share")))
            self.assertEqual(p.returncode, 0, p.stderr)
            env = {k: v for k, v in os.environ.items() if not k.startswith("TICKETS_")}
            env["PATH"] = binp + os.pathsep + env["PATH"]
            # tk only finds .tickets, so give it one
            proj = os.path.join(tmp, "proj")
            shutil.copytree(TDIR, os.path.join(proj, ".tickets"))
            out = subprocess.run(["tk", "next", "--json"], cwd=proj, env=env,
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["tickets"][0]["id"], "t-active")
            out = subprocess.run(["tk", "triage", "--only", "cycle"], cwd=proj, env=env,
                                 capture_output=True, text=True)
            self.assertIn("cyc-1", out.stdout)
            helptext = subprocess.run(["tk", "help"], env=env, capture_output=True, text=True).stdout
            self.assertIn("next", helptext)
            # tk's own ready agrees with tk-next on which tickets are ready
            tk_ready = {l.split()[0] for l in subprocess.run(
                ["tk", "ready"], cwd=proj, env=env, capture_output=True, text=True).stdout.splitlines()}
            ours = {t["id"] for t in json.loads(subprocess.run(
                ["tk", "next", "--json"], cwd=proj, env=env, capture_output=True, text=True).stdout)["tickets"]}
            # Expected differences: tk skips t-unblocker (no id field, status "Open")
            # and can't read t-blocked's block-style deps list (what tk-format flags).
            skip = {"t-unblocker", "t-blocked"}
            self.assertEqual(tk_ready - skip, ours - skip)


if __name__ == "__main__":
    unittest.main()
