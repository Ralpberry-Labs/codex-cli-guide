import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import agents_chain as ac  # noqa: E402


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class TestChain(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.home = os.path.join(t, "home")
        self.repo = os.path.join(t, "repo")
        os.makedirs(os.path.join(self.repo, ".git"))
        write(os.path.join(self.home, "AGENTS.md"), "global rules")
        write(os.path.join(self.repo, "AGENTS.md"), "root rules")
        write(os.path.join(self.repo, "services/payments/AGENTS.md"), "ignored")
        write(os.path.join(self.repo, "services/payments/AGENTS.override.md"), "payments rules")
        write(os.path.join(self.repo, "services/search/AGENTS.md"), "")  # empty: skipped
        os.makedirs(os.path.join(self.repo, "services/payments/api"))

    def tearDown(self):
        self.tmp.cleanup()

    def rel(self, entries):
        return [os.path.relpath(e.path, self.tmp.name) for e in entries]

    def test_order_and_override(self):
        es = ac.discover(os.path.join(self.repo, "services/payments/api"), self.home)
        self.assertEqual(self.rel(es), ["home/AGENTS.md", "repo/AGENTS.md",
                                        "repo/services/payments/AGENTS.override.md"])
        self.assertEqual(es[2].shadowed, ["AGENTS.md"])
        self.assertEqual(es[0].scope, "global")

    def test_global_override_wins(self):
        write(os.path.join(self.home, "AGENTS.override.md"), "temporary")
        es = ac.discover(self.repo, self.home)
        self.assertEqual(self.rel(es)[0], "home/AGENTS.override.md")

    def test_empty_skipped(self):
        es = ac.discover(os.path.join(self.repo, "services/search"), self.home)
        self.assertEqual(self.rel(es), ["home/AGENTS.md", "repo/AGENTS.md"])

    def test_fallback_names(self):
        write(os.path.join(self.repo, "docs/TEAM_GUIDE.md"), "team")
        self.assertEqual(len(ac.discover(os.path.join(self.repo, "docs"), self.home)), 2)
        es = ac.discover(os.path.join(self.repo, "docs"), self.home, fallbacks=["TEAM_GUIDE.md"])
        self.assertTrue(es[-1].path.endswith("TEAM_GUIDE.md"))

    def test_no_git_root_checks_only_cwd(self):
        other = os.path.join(self.tmp.name, "loose", "sub")
        write(os.path.join(self.tmp.name, "loose", "AGENTS.md"), "parent")
        write(os.path.join(other, "AGENTS.md"), "here")
        es = ac.discover(other, self.home)
        self.assertEqual(self.rel(es), ["home/AGENTS.md", "loose/sub/AGENTS.md"])

    def test_byte_limit(self):
        es = ac.discover(os.path.join(self.repo, "services/payments"), self.home, max_bytes=5)
        self.assertFalse(es[1].truncated)
        self.assertTrue(es[2].truncated)
        out = ac.report(es, 5)
        self.assertIn("SKIPPED", out)
        self.assertIn("WARNING", out)

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ac.main([self.repo, "--codex-home", self.home])
        self.assertIn("Load order", buf.getvalue())
        self.assertIn("1. [global]", buf.getvalue())

    def test_templates_are_small(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        tdir = os.path.join(root, "templates")
        for name in os.listdir(tdir):
            if name.endswith(".md"):
                self.assertLess(os.path.getsize(os.path.join(tdir, name)), ac.DEFAULT_MAX_BYTES // 4, name)


class TestSkillTemplates(unittest.TestCase):
    def test_skill_frontmatter(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sdir = os.path.join(root, "templates", "skills")
        found = 0
        for name in os.listdir(sdir):
            path = os.path.join(sdir, name, "SKILL.md")
            if not os.path.isfile(path):
                continue
            found += 1
            text = open(path).read()
            self.assertTrue(text.startswith("---\n"), name)
            front = text.split("---\n")[1]
            fields = dict(line.split(":", 1) for line in front.strip().splitlines())
            self.assertEqual(fields["name"].strip(), name)
            self.assertGreater(len(fields["description"].strip()), 20)
        self.assertGreaterEqual(found, 1)


if __name__ == "__main__":
    unittest.main()
