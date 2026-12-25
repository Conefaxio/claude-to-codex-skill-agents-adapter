import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
S=ROOT/"claude-to-codex-adapter-cca/scripts"
SRC=ROOT/"examples/explanatory-output-style/source"
GEN=ROOT/"examples/explanatory-output-style/generated"
EV=ROOT/"docs/evidence"
sys.path.insert(0,str(S))
import adapter,install
class Qualification(unittest.TestCase):
    def test_frozen_contract(self):
        self.assertEqual(hashlib.sha256((ROOT/"docs/qualification/INFORME-PREVIO.md").read_bytes()).hexdigest(),"34a3d45f3dc7336ca746d42ed2f4bd72eccc59d2d60eb43446f2a8d869b6c627")
        self.assertEqual(adapter.sha(adapter.encoded(adapter.analyze(SRC))),"bbbdd41b0e5fc8bfae8529b15255f65f1815c7cee000c737c02c5262e9e2eb82")
    def test_generated_matches_pinned_source(self):
        m,_=install.verified_candidate(GEN)
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"built"
            plan=adapter.analyze(SRC);adapter.build(SRC,p,adapter.sha(adapter.encoded(plan)))
            self.assertEqual(adapter.inventory(p),adapter.inventory(GEN))
        self.assertEqual(len(m),9)
    def test_native_evidence(self):
        context=json.loads((GEN/"H001.json").read_text())["hookSpecificOutput"]["additionalContext"]
        h=hashlib.sha256(context.encode()).hexdigest();self.assertEqual(len(context),1018)
        data=[json.loads(x) for x in (EV/"native-observations.jsonl").read_text().splitlines()]
        self.assertEqual(len(data),3)
        for i,entry in enumerate(data):
            hits=[x for x in entry["observations"] if "context_sha256" in x]
            self.assertEqual(len(hits),i)
            for match in hits:self.assertEqual(match,{"role":"developer","context_sha256":h,"occurrences":1})
        self.assertEqual(data[1]["observations"][-1]["prompt"],"STYLE_PROBE_START")
        self.assertEqual(data[2]["observations"][-1]["prompt"],"STYLE_PROBE_RESUME")
    def test_failure_and_rollback_evidence(self):
        self.assertIn("charmap codec",(EV/"A3-WINDOWS-FAIL.txt").read_text())
        self.assertIn("ROLLBACK_CONFIRMED_ABSENT",(EV/"rollback.txt").read_text())
if __name__=="__main__":unittest.main(verbosity=2)
