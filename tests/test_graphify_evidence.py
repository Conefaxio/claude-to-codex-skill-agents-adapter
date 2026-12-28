import contextlib, io, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
S=ROOT/"claude-to-codex-adapter-cca/scripts"
sys.path.insert(0,str(S))
import adapter, graphify_evidence as g, workflow
from report_data import load_report

SRC=ROOT/"examples/explanatory-output-style/source"
URL="https://github.com/anthropics/claude-plugins-official/tree/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/explanatory-output-style"
REAL_RUN=subprocess.run

def raw(files):
    nodes=[{"id":str(i),"source_file":f} for i,f in enumerate(sorted(files))]
    return {"nodes":nodes,"edges":[],"hyperedges":[],"input_tokens":0,"output_tokens":0}

class GraphEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
        self.project=self.root/"target";self.project.mkdir();self.work=self.root/"work"
        self.target=self.project/".codex/hooks.json";self.invocations=[]
    def tearDown(self):self.tmp.cleanup()
    def snapshot(self,url,work):
        remote,ref,scope=workflow.parse_url(url)
        dest=work/"source";shutil.copytree(SRC,dest)
        return dest,ref,remote,scope
    def run_graph(self,args,**kw):
        if g.RUNNER not in args:return REAL_RUN(args,**kw)
        self.invocations.append((args,kw))
        corpus=pathlib.Path(args[args.index("extract")+1]);out=pathlib.Path(args[args.index("--out")+1])/"graphify-out"
        out.mkdir();(out/"graph.json").write_bytes(adapter.encoded(raw(adapter.inventory(corpus))))
        return subprocess.CompletedProcess(args,0,b"",b"")
    def prepare(self,runner=None):
        with contextlib.redirect_stdout(io.StringIO()) as stdout,patch.object(workflow,"snapshot",self.snapshot),patch.object(g.subprocess,"run",runner or self.run_graph):
            workflow.prepare(URL,self.project,self.work,pathlib.Path(sys.executable).absolute())
        # Opt-in prepare preserves the JSON stdout contract.
        self.assertEqual(json.loads(stdout.getvalue())["status"],"AWAITING_APPROVAL")
        return adapter.read_json(self.work/"preflight.json")
    def assert_graphify_report(self,evidence):
        # The report renderer always writes UTF-8, including visual glyphs.
        self.assertIn("Graphify structural evidence",(self.work/"report.html").read_text(encoding="utf-8"))
        self.assertEqual(load_report(self.work)["graphify"]["comparison"],evidence["comparison"])
    def test_two_graphs_hash_bound_apply_rollback(self):
        p=self.prepare();e=p["plan"]["graphify_evidence"]
        self.assertEqual(e["comparison"]["mappings"][0]["status"],"OBSERVED_BOTH")
        self.assertTrue(e["source"]["graph_sha256"])
        self.assertTrue(e["target"]["graph_sha256"])
        self.assertFalse(self.target.exists())
        self.assertFalse((self.work/"candidate").exists())
        self.assert_graphify_report(e)
        with contextlib.redirect_stdout(io.StringIO()):
            workflow.apply(self.work,p["plan_sha256"])
            self.assertTrue(self.target.is_file())
            self.assertTrue(adapter.read_json(self.work/"implementation.json")["graphify_candidate_bytes_match"])
            self.assertEqual(load_report(self.work)["graphify"]["candidate_bytes_match"],True)
            workflow.rollback(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_report_utf8_with_legacy_cp1252_default(self):
        # Reproduce Windows runner's default text encoding without changing the
        # whole process locale. Explicit UTF-8 readers must remain unaffected.
        read_text=pathlib.Path.read_text
        def legacy_default(path,encoding=None,errors=None):
            return read_text(path,encoding=encoding or "cp1252",errors=errors)
        with patch.object(pathlib.Path,"read_text",legacy_default):
            p=self.prepare()
            self.assert_graphify_report(p["plan"]["graphify_evidence"])
        self.assertFalse(self.target.exists())
    def test_clean_environment_and_code_only_arguments(self):
        with patch.dict(os.environ,{"OPENAI_API_KEY":"synthetic-secret","GRAPHIFY_BACKEND":"openai","PYTHONPATH":"untrusted","HTTP_PROXY":"untrusted"}):
            self.prepare()
        self.assertEqual(len(self.invocations),2)
        for args,kw in self.invocations:
            self.assertIn("--code-only",args);self.assertIn("--no-cluster",args);self.assertIn("--max-workers=1",args)
            self.assertIn("-I",args);self.assertIn("-B",args)
            self.assertEqual(kw["env"]["GRAPHIFY_BACKEND"],"none")
            self.assertFalse(set(("OPENAI_API_KEY","PYTHONPATH","HTTP_PROXY")) & set(kw["env"]))
        self.assertFalse((self.work/"graphify-source/corpus/.claude-plugin/plugin.json").exists())
        self.assertFalse((self.work/"graphify-target/corpus/upstream").exists())
    def test_tampered_graph_blocked_before_install(self):
        p=self.prepare();path=self.work/"graphify-source/output/graphify-out/graph.json"
        path.write_text("{}")
        with self.assertRaises(ValueError):workflow.apply(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_missing_graph_blocked_before_install(self):
        p=self.prepare();(self.work/"graphify-target/output/graphify-out/graph.json").unlink()
        with self.assertRaises(ValueError):workflow.apply(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_stale_corpus_blocked(self):
        p=self.prepare();(self.work/"graphify-source/corpus/hooks-handlers/session-start.sh").write_text("altered")
        with self.assertRaises(ValueError):workflow.apply(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_changed_source_blocked(self):
        p=self.prepare();(self.work/"source/README.md").write_text("altered")
        with self.assertRaises(ValueError):workflow.apply(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_preview_bytes_mismatch_blocked(self):
        p=self.prepare()
        real_build=adapter.build
        def changed(src,candidate,sha):
            real_build(src,candidate,sha)
            (candidate/"H001.py").write_text("# drift")
        with patch.object(adapter,"build",changed),self.assertRaises(ValueError):workflow.apply(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
    def test_extractor_failure_blocks_no_fallback(self):
        def failure(args,**kw):return subprocess.CompletedProcess(args,2,b"",b"")
        with patch.object(workflow,"snapshot",self.snapshot),patch.object(g.subprocess,"run",failure),self.assertRaises(ValueError):
            workflow.prepare(URL,self.project,self.work,pathlib.Path(sys.executable).absolute())
        self.assertFalse((self.work/"preflight.json").exists());self.assertFalse(self.target.exists())
        self.assertEqual(load_report(self.work)["status"],"BLOCKED")
    def test_graph_does_not_unlock_unsupported_hooks(self):
        def unsupported(url,work):
            s,ref,remote,scope=self.snapshot(url,work)
            q=s/"hooks/hooks.json";a=adapter.read_json(q);a["hooks"]["PreToolUse"]=a["hooks"].pop("SessionStart");q.write_text(json.dumps(a))
            return s,ref,remote,scope
        with patch.object(workflow,"snapshot",unsupported),patch.object(g.subprocess,"run",self.run_graph),self.assertRaises(ValueError):
            workflow.prepare(URL,self.project,self.work,pathlib.Path(sys.executable).absolute())
        self.assertEqual(load_report(self.work)["status"],"BLOCKED")
        self.assertIn("graphify",load_report(self.work))
        self.assertFalse((self.work/"preflight.json").exists());self.assertFalse(self.target.exists())
    def test_component_inventory_tracks_marketplace_handler_and_client_metadata(self):
        files={p:"synthetic" for p in (".claude-plugin/marketplace.json","hooks-handlers/session-start.sh",".mcp.json","skills/example/SKILL.md","agents/reviewer.md")}
        by_path={r["path"]:r["kind"] for r in g.component_inventory(files)}
        self.assertEqual(by_path,{".claude-plugin/marketplace.json":"plugin/settings","hooks-handlers/session-start.sh":"hook",".mcp.json":"MCP configuration","skills/example/SKILL.md":"skill","agents/reviewer.md":"agent"})
    def test_reject_invalid_graph_provenance_or_tokens(self):
        corpus={"a.py":"x"}
        for change in ({"input_tokens":1},{"nodes":[{"id":"1","source_file":"../secret"}]},
                       {"edges":[{"source":"0","target":"bad","source_file":"a.py","relation":"calls"}]},
                       {"edges":[{"source":"0","target":"0","source_file":"../secret","relation":"calls"}]}):
            with self.subTest(change=change),self.assertRaises(ValueError):g.summarize({**raw(corpus),**change},corpus)
    def test_explicit_mapping_reports_unobserved_not_functional_failure(self):
        base={"input_manifest":{"a.py":"x","b.py":"z"},"corpus_manifest":{"a.py":"x","b.py":"z"},"components":[],"observed_files":["a.py","b.py"],"cross_file_edges":[{"from":"a.py","to":"b.py","relation":"calls","confidence":"EXTRACTED","source_file":"a.py"}]}
        target={"input_manifest":{"a.py":"y","b.py":"z"},"corpus_manifest":{"a.py":"y","b.py":"z"},"components":[],"observed_files":["b.py"],"cross_file_edges":[]}
        result=g.compare(base,target,[{"id":"A","source":"a.py","target":"a.py"},{"id":"B","source":"b.py","target":"b.py"}])
        self.assertEqual(result["mappings"][0]["status"],"UNOBSERVED")
        self.assertEqual(result["source_cross_file_relations"][0]["status"],"NOT_OBSERVED_TARGET")
        self.assertIn("never proof",result["warning"])
    def test_network_and_process_guard_rejects_attempts_even_if_caught(self):
        # Exercise the actual embedded bootstrap with no third-party dependency.
        # Substitute an inert fake main before code executes; no real socket or child starts.
        for event in ("socket.connect","socket.gethostname","subprocess.Popen"):
            code=("import importlib.metadata,runpy,sys\n"
                  "importlib.metadata.version=lambda _: '0.9.136'\n"
                  "def fake(*a,**kw):\n"
                  " try:sys.audit("+repr(event)+")\n"
                  " except PermissionError:pass\n"
                  "runpy.run_module=fake\n"+g.RUNNER)
            proc=REAL_RUN([sys.executable,"-I","-B","-c",code],capture_output=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertIn(b"CCA blocked network/process operation",proc.stderr)
    @unittest.skipUnless(os.environ.get("CCA_GRAPHIFY_TEST_PYTHON"),"optional real Graphify test interpreter not provided")
    def test_real_graphify_prepare_apply_rollback(self):
        with patch.object(workflow,"snapshot",self.snapshot),contextlib.redirect_stdout(io.StringIO()):
            workflow.prepare(URL,self.project,self.work,pathlib.Path(os.environ["CCA_GRAPHIFY_TEST_PYTHON"]))
            p=adapter.read_json(self.work/"preflight.json");e=p["plan"]["graphify_evidence"]
            self.assertEqual(e["comparison"]["mappings"][0]["status"],"OBSERVED_BOTH")
            self.assertGreater(e["source"]["nodes"],0);self.assertGreater(e["target"]["nodes"],0)
            self.assertEqual((e["source"]["input_tokens"],e["target"]["output_tokens"]),(0,0))
            self.assertFalse(self.target.exists())
            workflow.apply(self.work,p["plan_sha256"])
            self.assertTrue(self.target.exists())
            workflow.rollback(self.work,p["plan_sha256"])
        self.assertFalse(self.target.exists())
if __name__=="__main__":unittest.main(verbosity=2)
