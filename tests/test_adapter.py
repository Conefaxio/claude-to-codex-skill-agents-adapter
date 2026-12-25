import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"claude-to-codex-adapter-cca/scripts"
sys.path.insert(0,str(SCRIPTS))
import adapter,install
def cmd(*args):
    return subprocess.run([sys.executable,"-B",*map(str,args)],capture_output=True,text=True)
class TestAdapter(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.t.name); self.src=self.root/"source";self.src.mkdir()
        (self.src/".claude-plugin").mkdir();(self.src/"hooks").mkdir()
        (self.src/"LICENSE").write_text("Synthetic test license marker")
        self.meta={"name":"synthetic-example","version":"0.0.1"}
        (self.src/".claude-plugin/plugin.json").write_text(json.dumps(self.meta))
        self.config={"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":'bash "${CLAUDE_PLUGIN_ROOT}/hooks/context.sh"'}]}]}}
        self.cfg=self.src/"hooks/hooks.json";self.cfg.write_text(json.dumps(self.config))
        self.script=self.src/"hooks/context.sh"
        self.payload={"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"Safe synthetic literal with $HOME and `echo NOT_RUN`"}}
        self.script.write_text("#!/bin/bash\n# sample\ncat << 'DATA'\n"+json.dumps(self.payload)+"\nDATA\nexit 0\n")
    def tearDown(self):self.t.cleanup()
    def call(self,*args,success=True):
        p=cmd(*args);self.assertEqual(p.returncode==0,success,p.stdout+p.stderr);return p
    def build(self):
        plan=adapter.analyze(self.src);out=self.root/"out"
        adapter.build(self.src,out,adapter.sha(adapter.encoded(plan)))
        return out
    def test_no_execution_literal(self):
        plan=adapter.analyze(self.src);self.assertEqual(plan["handlers"][0]["output"],self.payload)
        self.assertFalse((self.root/"out").exists())
    def test_build_exact_reproducible(self):
        out=self.build(); out2=self.root/"out2"
        plan=adapter.analyze(self.src);adapter.build(self.src,out2,adapter.sha(adapter.encoded(plan)))
        self.assertEqual(adapter.inventory(out),adapter.inventory(out2))
        self.assertEqual(json.loads(self.call(out/"H001.py").stdout),self.payload)
    def test_unicode_preflight_ascii_console(self):
        original=self.script.read_text()
        self.script.write_text(original.replace("Safe synthetic",r"\u2605 synthetic"))
        env=dict(os.environ,PYTHONIOENCODING="ascii")
        p=subprocess.run([sys.executable,"-B",str(SCRIPTS/"adapter.py"),"analyze",str(self.src)],capture_output=True,text=True,env=env)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn(chr(0x2605),json.loads(p.stdout)["plan"]["handlers"][0]["output"]["hookSpecificOutput"]["additionalContext"])
    def test_extra_shell_operation(self):
        with self.script.open("a") as f:f.write("touch MALICIOUS_SYNTHETIC\n")
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_unquoted_heredoc(self):
        self.script.write_text(self.script.read_text().replace("'DATA'","DATA"))
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_unsupported_event(self):
        self.config["hooks"]["MessageDisplay"]=self.config["hooks"].pop("UserPromptSubmit");self.cfg.write_text(json.dumps(self.config))
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_unsupported_field(self):
        self.script.write_text(self.script.read_text().replace('"additionalContext"','"unsupportedField"'))
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_unclassified_extra(self):
        (self.src/"unexpected.py").write_text("raise RuntimeError")
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_unrecognized_manifest_capability(self):
        self.meta["agents"]=["agent.md"];(self.src/".claude-plugin/plugin.json").write_text(json.dumps(self.meta))
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_source_changed(self):
        plan=adapter.analyze(self.src);self.script.write_text(self.script.read_text().replace("Safe","Changed"))
        with self.assertRaises(ValueError):adapter.build(self.src,self.root/"out",adapter.sha(adapter.encoded(plan)))
        self.assertFalse((self.root/"out").exists())
    def test_path_traversal(self):
        self.config["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]='bash "${CLAUDE_PLUGIN_ROOT}/../escape.sh"';self.cfg.write_text(json.dumps(self.config))
        with self.assertRaises(ValueError):adapter.analyze(self.src)
    def test_bad_sha(self):
        with self.assertRaises(ValueError):adapter.build(self.src,self.root/"out","invalid")
    def test_candidate_tamper(self):
        out=self.build();(out/"H001.py").write_text("print('bad')")
        with self.assertRaises(ValueError):install.verified_candidate(out)
    def test_install_rollback_bytes(self):
        out=self.build();project=self.root/"target";project.mkdir();(project/".codex").mkdir()
        target=project/".codex/hooks.json";original=b'{ "hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo existing"}]}]} }\n'
        target.write_bytes(original)
        p=json.loads(self.call(SCRIPTS/"install.py",out,project).stdout)
        self.call(SCRIPTS/"install.py",out,project,"--apply","--approve-sha",p["plan_sha256"])
        new=json.loads(target.read_text());self.assertEqual(new["hooks"]["Stop"],json.loads(original)["hooks"]["Stop"])
        self.call(SCRIPTS/"install.py",out,project,"--rollback","--approve-sha",p["plan_sha256"])
        self.assertEqual(target.read_bytes(),original)
    def test_refuse_changed_config(self):
        out=self.build();project=self.root/"target";project.mkdir()
        p=json.loads(self.call(SCRIPTS/"install.py",out,project).stdout);(project/".codex").mkdir();t=project/".codex/hooks.json";t.write_text("{}")
        self.call(SCRIPTS/"install.py",out,project,"--apply","--approve-sha",p["plan_sha256"],success=False)
        self.assertEqual(t.read_text(),"{}")
    def test_rollback_conflict(self):
        out=self.build();project=self.root/"target";project.mkdir()
        p=json.loads(self.call(SCRIPTS/"install.py",out,project).stdout)
        self.call(SCRIPTS/"install.py",out,project,"--apply","--approve-sha",p["plan_sha256"])
        t=project/".codex/hooks.json";t.write_text("{}")
        self.call(SCRIPTS/"install.py",out,project,"--rollback","--approve-sha",p["plan_sha256"],success=False)
        self.assertEqual(t.read_text(),"{}")
    def test_no_license(self):
        (self.src/"LICENSE").unlink()
        with self.assertRaises(ValueError):adapter.analyze(self.src)
if __name__=="__main__":unittest.main(verbosity=2)
