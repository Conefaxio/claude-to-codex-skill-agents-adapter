import contextlib,io,json,os,pathlib,shutil,subprocess,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"claude-to-codex-adapter-cca/scripts"
sys.path.insert(0,str(SCRIPTS))
import workflow,adapter
SRC=ROOT/"examples/explanatory-output-style/source"
URL="https://github.com/anthropics/claude-plugins-official/tree/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/explanatory-output-style"
class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
        self.project=self.root/"target";self.project.mkdir();self.work=self.root/"work"
        self.target=self.project/".codex/hooks.json"
    def tearDown(self):self.tmp.cleanup()
    def snapshot(self,url,work):
        remote,ref,scope=workflow.parse_url(url);dest=work/"source";shutil.copytree(SRC,dest)
        return dest,ref,remote,scope
    def prepare(self):
        with contextlib.redirect_stdout(io.StringIO()),patch.object(workflow,"snapshot",self.snapshot):workflow.prepare(URL,self.project,self.work)
        return json.loads((self.work/"preflight.json").read_text())["plan_sha256"]
    def test_url_parse(self):
        r,ref,scope=workflow.parse_url(URL)
        self.assertEqual(ref,"c9308d8f85c0dd11919e9c9620743e5246980241");self.assertTrue(scope.endswith("explanatory-output-style"))
    def test_reject_invalid_url(self):
        for url in ("file:///tmp/a","https://user@github.com/a/b","https://github.com.evil.example/a/b","https://github.com/a/b?token=bad","https://github.com/a/b/tree/main/c"):
            with self.subTest(url=url),self.assertRaises(ValueError):workflow.parse_url(url)
    def test_reject_unsafe_path(self):
        for path in ("../outside",".GIT/config","CON","x/NUL.txt","x/file:stream","x/.env","x/key.pem"):
            with self.subTest(path=path),self.assertRaises(ValueError):workflow.safe_tree_path(path)
    def test_plan_no_target_mutation(self):
        sha=self.prepare();self.assertEqual(len(sha),64);self.assertFalse(self.target.exists());self.assertFalse((self.work/"candidate").exists())
    def test_single_approval_and_rollback(self):
        sha=self.prepare()
        with contextlib.redirect_stdout(io.StringIO()):workflow.apply(self.work,sha)
        self.assertTrue(self.target.is_file())
        data=json.loads((self.work/"implementation.json").read_text())
        self.assertEqual(data["tests"][0]["status"],"PASS")
        self.assertEqual(data["tests"][0]["expected_sha256"],data["tests"][0]["actual_sha256"])
        with contextlib.redirect_stdout(io.StringIO()):workflow.rollback(self.work,sha)
        self.assertFalse(self.target.exists())
    def test_wrong_approval(self):
        self.prepare()
        with self.assertRaises(ValueError):workflow.apply(self.work,"bad")
        self.assertFalse(self.target.exists())
    def test_changed_source(self):
        sha=self.prepare()
        p=self.work/"source/README.md";p.write_text("changed")
        with self.assertRaises(ValueError):workflow.apply(self.work,sha)
        self.assertFalse(self.target.exists())
    def test_changed_target(self):
        sha=self.prepare();self.target.parent.mkdir();self.target.write_text("{}")
        with self.assertRaises(ValueError):workflow.apply(self.work,sha)
        self.assertEqual(self.target.read_text(),"{}")
    def test_unsupported_not_installed(self):
        def unsupported(url,work):
            s,ref,remote,scope=self.snapshot(url,work)
            p=s/"hooks/hooks.json";a=json.loads(p.read_text());a["hooks"]["MessageDisplay"]=a["hooks"].pop("SessionStart");p.write_text(json.dumps(a));return s,ref,remote,scope
        with patch.object(workflow,"snapshot",unsupported),self.assertRaises(ValueError):workflow.prepare(URL,self.project,self.work)
        self.assertTrue((self.work/"blocked.json").exists());self.assertFalse(self.target.exists())
    def test_user_scope_setup_round_trip(self):
        home=self.root/"fake-home";home.mkdir()
        env=dict(os.environ,HOME=str(home),USERPROFILE=str(home))
        cli=[sys.executable,"-I","-B",str(ROOT/"tools/setup_skill.py"),"--user"]
        plan=json.loads(subprocess.check_output(cli,env=env,text=True))
        subprocess.run(cli+["--apply","--approve-sha",plan["plan_sha256"]],env=env,check=True,capture_output=True)
        target=home/".agents/skills/claude-to-codex-adapter-cca"
        self.assertTrue((target/"SKILL.md").exists());self.assertTrue((target/"scripts/workflow.py").exists())
        subprocess.run(cli+["--uninstall","--approve-sha",plan["plan_sha256"]],env=env,check=True,capture_output=True)
        self.assertFalse(target.exists())
if __name__=="__main__":unittest.main(verbosity=2)
