import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/marketplace_check.py"
sys.path.insert(0, str(ROOT / "tools"))
import marketplace_check as mc

class TestMarketplaceCheck(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.plugin = self.workspace / "plugin"
        self.plugin.mkdir()
        (self.plugin / ".claude-plugin").mkdir()
        (self.plugin / "hooks").mkdir()
        (self.plugin / "LICENSE").write_text("Synthetic fixture license", encoding="utf-8")
        (self.plugin / ".claude-plugin/plugin.json").write_text('{"name":"fixture"}', encoding="utf-8")
        (self.plugin / "hooks/hooks.json").write_text(json.dumps({"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":'bash "${CLAUDE_PLUGIN_ROOT}/hooks/context.sh"'}]}]}}), encoding="utf-8")
        self.script = self.plugin / "hooks/context.sh"
        self.script.write_text("cat << 'END'\n"+json.dumps({"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"literal data ::warning::NOT_EXECUTED $(echo NO)"}})+"\nEND\n", encoding="utf-8")
        self.output = self.root / "outputs.txt"
        self.output.touch()

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, relative="plugin"):
        env = dict(os.environ, GITHUB_WORKSPACE=str(self.workspace), GITHUB_OUTPUT=str(self.output),
                   RUNNER_TEMP=str(self.root), CCA_SOURCE_DIR=relative)
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT)], env=env, capture_output=True, text=True)
        outputs = dict(line.split("=", 1) for line in self.output.read_text(encoding="utf-8").splitlines())
        data = json.loads(pathlib.Path(outputs["report-path"]).read_text(encoding="utf-8"))
        return result, outputs, data

    def test_supported_and_identical_plan(self):
        before = mc.adapter.inventory(self.plugin)
        result, outputs, data = self.invoke()
        self.assertEqual(result.returncode, 0)
        plan = mc.adapter.analyze(self.plugin)
        self.assertEqual(data["plan"], plan)
        self.assertEqual(outputs["plan-sha256"], mc.adapter.sha(mc.adapter.encoded(plan)))
        self.assertEqual(outputs["status"], "SUPPORTED_STATIC")
        self.assertNotIn("NOT_EXECUTED", result.stdout + result.stderr)
        self.assertEqual(mc.adapter.inventory(self.plugin), before)

    def test_unsupported_is_failure_and_no_code_executes(self):
        self.script.write_text("touch EXECUTED\n", encoding="utf-8")
        result, outputs, data = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(outputs["status"], "BLOCKED")
        self.assertEqual(outputs["plan-sha256"], "")
        self.assertIn("reason", data)
        self.assertFalse((self.plugin / "EXECUTED").exists())

    def test_path_escape_and_absolute_refused(self):
        for value in ("../outside", str(self.root), "C:foo", "plugin/../plugin", ".git", "plugin\\hooks"):
            self.assertEqual(mc.check(self.workspace, value)["status"], "BLOCKED", value)

    def test_extra_file_and_sensitive_name_refused(self):
        (self.plugin / "new.py").write_text("unexpected", encoding="utf-8")
        self.assertEqual(mc.check(self.workspace, "plugin")["status"], "BLOCKED")
        (self.plugin / "new.py").unlink()
        (self.plugin / ".env.fixture").write_text("not a secret", encoding="utf-8")
        self.assertEqual(mc.check(self.workspace, "plugin")["status"], "BLOCKED")

    def test_agents_doc_over_budget_is_blocked(self):
        (self.plugin / "AGENTS.md").write_bytes(b"x" * 32769)
        result = mc.check(self.workspace, "plugin")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("byte budget", result["reason"])

    def test_large_file_refused(self):
        (self.plugin / "README.md").write_bytes(b"x" * 1_000_001)
        self.assertEqual(mc.check(self.workspace, "plugin")["status"], "BLOCKED")

    def test_symbolic_link_refused(self):
        try:
            (self.plugin / "link").symlink_to(self.root, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("native symlink creation unavailable")
        self.assertEqual(mc.check(self.workspace, "plugin")["status"], "BLOCKED")

    def test_report_only_under_runner_temp(self):
        _, outputs, _ = self.invoke()
        report = pathlib.Path(outputs["report-path"])
        self.assertTrue(report.resolve(strict=True).is_relative_to(self.root.resolve(strict=True)))
        self.assertFalse(report.resolve(strict=True).is_relative_to(self.workspace.resolve(strict=True)))

if __name__ == "__main__":
    unittest.main()
