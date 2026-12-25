import json,pathlib,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];S=ROOT/"claude-to-codex-adapter-cca/scripts"
sys.path.insert(0,str(S))
from render_report import render
from report_data import load_report
import adapter
class Report(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
        a=adapter.analyze(ROOT/"examples/explanatory-output-style/source")
        self.plan={"analysis":a,"project":str(self.root/"project"),"commit":"c9308d8f85c0dd11919e9c9620743e5246980241","scope":"plugins/explanatory-output-style","repository":"https://github.com/anthropics/claude-plugins-official.git","permissions":["Write candidate","Modify project config","Review native hooks"],"gaps":["Native behavior pending"],"existing_hooks_sha256":None}
        self.write_plan()
    def tearDown(self):self.tmp.cleanup()
    def write_plan(self):
        self.sha=adapter.sha(adapter.encoded(self.plan));(self.root/"preflight.json").write_bytes(adapter.encoded({"plan":self.plan,"plan_sha256":self.sha}))
    def test_valid_plan_projection(self):
        d=load_report(self.root);self.assertEqual(d["status"],"AWAITING_APPROVAL");self.assertEqual(d["coverage"],{"supported":1,"total":1});self.assertEqual(d["plan_sha256"],self.sha)
    def test_html_content_escaped(self):
        self.plan["permissions"]=["</script><script>throw new Error('unsafe')</script>"];self.write_plan();out=self.root/"report.html"
        render(self.root,out)
        html=out.read_text(encoding="utf-8");self.assertNotIn("</script><script>throw",html);self.assertIn(r"\u003c/script\u003e",html)
        self.assertIn("Approval happens in Codex",html)
    def test_demo_masks_project(self):
        output=self.root/"demo.html";render(self.root,output,True)
        self.assertNotIn(str(self.root/"project"),output.read_text(encoding="utf-8"));self.assertTrue(load_report(self.root,True)["demo"])
    def test_plan_tamper(self):
        p=self.root/"preflight.json";data=json.loads(p.read_text());data["plan"]["commit"]="changed";p.write_text(json.dumps(data))
        with self.assertRaises(ValueError):load_report(self.root)
    def test_blocked_no_approval(self):
        (self.root/"preflight.json").unlink();(self.root/"blocked.json").write_text(json.dumps({"reason":"Unsupported event","action":"No installation"}))
        d=load_report(self.root);self.assertEqual(d["status"],"BLOCKED");self.assertNotIn("plan_sha256",d)
if __name__=="__main__":unittest.main(verbosity=2)
