import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];SCRIPT=ROOT/"tools/setup_skill.py"
class SkillInstall(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.project=pathlib.Path(self.tmp.name);self.dest=self.project/".agents/skills/claude-to-codex-adapter-cca"
    def tearDown(self):self.tmp.cleanup()
    def call(self,*args,ok=True):
        p=subprocess.run([sys.executable,"-I","-B",str(SCRIPT),str(self.project),*args],capture_output=True,text=True)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr);return p.stdout
    def plan(self):return json.loads(self.call())["plan_sha256"]
    def test_read_only_plan(self):
        self.assertEqual(len(self.plan()),64);self.assertFalse(self.dest.exists())
    def test_install_remove(self):
        sha=self.plan();self.call("--apply","--approve-sha",sha)
        self.assertTrue((self.dest/"SKILL.md").is_file());self.assertFalse((self.project/".codex").exists())
        self.call("--uninstall","--approve-sha",sha);self.assertFalse(self.dest.exists())
    def test_interactive_install_uninstall(self):
        cli=[sys.executable,"-I","-B",str(SCRIPT),str(self.project)]
        no=subprocess.run(cli+["--interactive"],input="n\n",capture_output=True,text=True,check=True)
        self.assertIn("DECLINED",no.stdout);self.assertFalse(self.dest.exists())
        yes=subprocess.run(cli+["--interactive"],input="y\n",capture_output=True,text=True,check=True)
        self.assertIn("SKILL_INSTALLED_NO_HOOKS",yes.stdout);self.assertTrue(self.dest.exists())
        subprocess.run(cli+["--uninstall","--interactive"],input="y\n",capture_output=True,text=True,check=True)
        self.assertFalse(self.dest.exists())
    def test_wrong_sha(self):
        self.call("--apply","--approve-sha","bad",ok=False);self.assertFalse(self.dest.exists())
    def test_refuse_existing(self):
        self.dest.mkdir(parents=True);(self.dest/"SKILL.md").write_text("existing")
        self.call(ok=False);self.assertEqual((self.dest/"SKILL.md").read_text(),"existing")
    def test_modified_skill(self):
        sha=self.plan();self.call("--apply","--approve-sha",sha)
        (self.dest/"SKILL.md").write_text("changed")
        self.call("--uninstall","--approve-sha",sha,ok=False);self.assertEqual((self.dest/"SKILL.md").read_text(),"changed")
    def test_unknown_file(self):
        sha=self.plan();self.call("--apply","--approve-sha",sha)
        (self.dest/"keep.txt").write_text("new")
        self.call("--uninstall","--approve-sha",sha,ok=False);self.assertTrue((self.dest/"keep.txt").exists())
if __name__=="__main__":unittest.main(verbosity=2)
