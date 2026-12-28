"""Safe projection of sealed workflow data for the read-only local interface."""
from __future__ import annotations
import json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import adapter

def progress(result):
    """Project observed snapshots only; no timer-driven or user-controlled advancement."""
    states = ["pending"] * 6
    labels = ["Not started"] * 6
    details = [
        "Inspect the source and pin its revision.",
        "Review compatibility, permissions and the exact plan hash in Codex.",
        "Generate the approved candidate without executing upstream hooks.",
        "Compare generated outputs with the pinned expected outputs.",
        "Verify the project configuration and installation receipt.",
        "Observe actual Codex behavior and native hook trust separately.",
    ]
    def mark(i, state, label, detail=None):
        states[i], labels[i] = state, label
        if detail is not None:
            details[i] = detail
    status = result["status"]
    if status == "BLOCKED" and "plan_sha256" not in result:
        mark(0, "blocked", "Blocked", "Compatibility gap. Assisted analysis is required before approval.")
    else:
        mark(0, "done", "Pinned", "Source revision and compatibility plan are recorded.")
        if status == "AWAITING_APPROVAL":
            mark(1, "current", "Awaiting approval", "Review the sealed plan. Approval is performed in Codex, not here.")
        else:
            mark(1, "done", "Plan matched", "The implementation receipt matches the approved plan hash.")
            mark(2, "done", "Recorded", "A candidate implementation receipt exists for this plan.")
            if result.get("static_qa_pass"):
                mark(3, "done", "Static pass", "Recorded handler outputs match the expected hashes; native behavior is still unverified.")
                if status == "ROLLED_BACK":
                    mark(4, "rolledback", "Restored", "The rollback receipt records restoration of the original configuration.")
                    mark(5, "pending", "Not qualified", "Rollback was recorded; no native qualification is claimed.")
                elif result.get("installation_verified"):
                    mark(4, "done", "Verified", "Installed hook bytes and receipt matched.")
                    mark(5, "current", "Native review", "Native trust and real Codex behavior still require separate evidence.")
                else:
                    mark(4, "current", "Not verified", "Static QA passed; current installation is not verified by this snapshot.")
            else:
                mark(3, "blocked", "Blocked", "The implementation receipt does not establish matching static outputs.")
    return [{"name": name, "state": state, "label": label, "detail": detail}
            for name, state, label, detail in zip(
                ["Analyze", "Approve", "Build", "Static QA", "Install", "Native QA"], states, labels, details)]

def load_report(work:pathlib.Path, demo=False):
    def graph_view(g):
        return {k:g[k] for k in ("version","mode","graph_sha256","nodes","edges","edge_confidence","observed_files","unobserved_code_files","not_submitted_to_graphify","components","input_tokens","output_tokens")}
    work=work.resolve(strict=True)
    preflight=work/"preflight.json"
    blocked=work/"blocked.json"
    if blocked.is_file() and not preflight.is_file():
        b=adapter.read_json(blocked)
        result={"status":"BLOCKED","title":"Compatibility gap detected","reason":str(b.get("reason","Unsupported capability")),"action":str(b.get("action","Assisted analysis required")),"demo":demo,"handlers":[]}
        if "graphify_source" in b:result["graphify"]={"source":graph_view(b["graphify_source"])}
        result["progress"]=progress(result)
        return result
    p=adapter.read_json(preflight);plan=p["plan"];sha=p["plan_sha256"]
    if adapter.sha(adapter.encoded(plan))!=sha:raise ValueError("preflight plan integrity mismatch")
    a=plan["analysis"]; coverage=a["estimated_handler_coverage"]
    handlers=[{"id":r["id"],"event":r["event"],"source":r["source"],"target":"Native "+r["event"]+" hook","status":"ELIGIBLE"} for r in a["handlers"]]
    result={"status":"AWAITING_APPROVAL","title":"Review compatibility","plugin":a["plugin"],
            "commit":plan["commit"],"scope":plan["scope"],"repository":plan["repository"],
            "project":"Sanitized project workspace" if demo else plan["project"],"plan_sha256":sha,
            "coverage":coverage,"permissions":plan["permissions"],"gaps":plan["gaps"],
            "handlers":handlers,"demo":demo,"tests":[],"native":"Not yet qualified"}
    if "graphify_evidence" in plan:
        g=plan["graphify_evidence"]
        result["graphify"]={"source":graph_view(g["source"]),"target":graph_view(g["target"]),"comparison":g["comparison"]}
    impl=work/"implementation.json"
    if impl.is_file():
        data=adapter.read_json(impl)
        if data.get("outer_sha256")!=sha:raise ValueError("implementation receipt mismatch")
        tests=data.get("tests",[])
        expected={r["id"]:adapter.sha(adapter.encoded(r["output"])) for r in a["handlers"]}
        valid=len(tests)==len(expected) and len({r.get("id") for r in tests})==len(expected) and all(r.get("id") in expected and r.get("status")=="PASS" and r.get("expected_sha256")==expected.get(r.get("id"))==r.get("actual_sha256") for r in tests)
        if "graphify" in result:
            valid=valid and data.get("graphify_candidate_bytes_match") is True
            result["graphify"]["candidate_bytes_match"]=data.get("graphify_candidate_bytes_match") is True
        result["static_qa_pass"]=valid
        result["tests"]=[{"id":r.get("id"),"status":r.get("status")} for r in tests]
        result["status"]="STATIC_QA_PASS" if valid else "BLOCKED"
        result["title"]="Static QA complete" if valid else "Validation blocked"
        if valid:
            for row in result["handlers"]:row["status"]="STATIC PASS"
        # Observe the specific native hook configuration; no manufactured trust claims.
        if not demo:
            project=pathlib.Path(plan["project"]);target=project/".codex/hooks.json";receipt=project/".codex-adapter/receipt.json"
            if target.is_file() and receipt.is_file():
                r=adapter.read_json(receipt)
                if r.get("plan_sha256")==data.get("install_sha256") and adapter.sha(target.read_bytes())==r.get("installed_sha256") and valid:
                    result["installation_verified"]=True
                    result["status"]="INSTALLED_UNTRUSTED"
                    result["title"]="Ready for native review"
            elif not target.exists() and plan.get("existing_hooks_sha256") is None and not receipt.exists() and valid:
                result["title"]="Static QA complete — not installed"
    rollback=work/"rollback.json"
    if rollback.is_file():
        back=adapter.read_json(rollback)
        if back.get("outer_sha256")!=sha or back.get("original_sha256")!=plan.get("existing_hooks_sha256"):raise ValueError("rollback receipt mismatch")
        if back.get("status")!="PASS" or not result.get("static_qa_pass"):raise ValueError("rollback not verified")
        result["status"]="ROLLED_BACK";result["title"]="Rollback recorded"
        result["installation_verified"]=False
    result["progress"]=progress(result)
    return result
