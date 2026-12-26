import pathlib
import sys
import tempfile
import unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "claude-to-codex-adapter-cca/scripts"))
from instruction_budget import validate, LIMIT
import adapter

class TestInstructionBudget(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.doc = self.root / "AGENTS.md"
    def tearDown(self):
        self.tmp.cleanup()
    def test_exact_utf8_limit_and_one_byte_over(self):
        self.doc.write_bytes(("é" * (LIMIT // 2)).encode("utf-8"))
        self.assertEqual(validate([self.doc]), LIMIT)
        with self.doc.open("ab") as stream:
            stream.write(b"x")
        with self.assertRaises(ValueError):
            validate([self.doc])
    def test_combined_chain_and_lower_limit(self):
        child = self.root / "child"
        child.mkdir()
        second = child / "AGENTS.md"
        self.doc.write_bytes(b"x" * 16384)
        second.write_bytes(b"y" * 16382)
        self.assertEqual(validate([self.doc, second]), LIMIT)
        with self.assertRaises(ValueError):
            validate([self.doc, second], LIMIT-1)
        second.write_bytes(b"y" * 16383)
        with self.assertRaises(ValueError):
            validate([self.doc, second])
    def test_invalid_utf8_and_duplicate_blocked(self):
        self.doc.write_bytes(b"\xff")
        with self.assertRaises(ValueError):
            validate([self.doc])
        self.doc.write_bytes(b"ok")
        with self.assertRaises(ValueError):
            validate([self.doc, self.doc])
    def test_static_compiler_does_not_generate_agents_md(self):
        source = ROOT / "tests/fixtures/marketplace_supported"
        plan = adapter.analyze(source)
        out = self.root / "candidate"
        adapter.build(source, out, adapter.sha(adapter.encoded(plan)))
        self.assertFalse(list(out.rglob("AGENTS.md")))
        self.assertFalse(list(out.rglob("AGENTS.override.md")))
