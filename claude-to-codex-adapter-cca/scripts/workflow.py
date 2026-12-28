#!/usr/bin/env python3
"""URL-to-plan-to-approved-candidate workflow; public GitHub HTTPS only."""
from __future__ import annotations
import argparse, contextlib, io, json, os, pathlib, re, subprocess, sys, urllib.parse
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import adapter, install, graphify_evidence
RELEASE="0.1.0-alpha.6"
HERE=pathlib.Path(__file__).resolve().parent

def parse_url(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.netloc.lower()!="github.com" or u.query or u.fragment:raise ValueError("use public https://github.com/owner/repo URL without query, credentials or fragment")
    parts=[x for x in u.path.strip("/").split("/") if x]
    if len(parts)<2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+",x) and x not in {".",".."} for x in parts):raise ValueError("unsafe repository URL")
    owner,repo=parts[:2];repo=repo.removesuffix(".git")
    if not repo or repo in {".",".."}:raise ValueError("invalid repository")
    ref="HEAD";scope=""
    # A pinned commit URL avoids ambiguity with branches containing slash.
    if len(parts)>2:
        if len(parts)<4 or parts[2]!="tree" or not re.fullmatch(r"[0-9a-fA-F]{40}",parts[3]):raise ValueError("for a plugin subdirectory provide its full commit-pinned GitHub tree URL")
        ref=parts[3].lower();scope="/".join(parts[4:])
    return f"https://github.com/{owner}/{repo}.git",ref,scope

def git(args, cwd=None):
    env=dict(os.environ)
    # Prevent inherited Git overrides from selecting arbitrary programs or credentials.
    for x in list(env):
        if x.startswith("GIT_"):env.pop(x,None)
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0")
    p=subprocess.run(["git","-c","credential.helper=","-c","protocol.file.allow=never","-c","protocol.ext.allow=never",*args],cwd=cwd,env=env,capture_output=True,timeout=120)
    if p.returncode:raise ValueError("Git source acquisition failed; supply public URL or reviewed local checkout")
    return p.stdout

def safe_tree_path(rel):
    q=pathlib.PurePosixPath(rel)
    if q.is_absolute() or not q.parts or any(x.lower() in {".","..",".git"} or x.lower().startswith(".env") or any(c in x for c in '<>:"\\|?*') or x.endswith((".", " ")) or pathlib.PureWindowsPath(x).is_reserved() for x in q.parts):raise ValueError("unsafe/sensitive source path")
    if q.suffix.lower() in {".pem",".pfx",".p12",".key"}:raise ValueError("sensitive source file type")
    return q

def snapshot(url,work):
    remote,ref,scope=parse_url(url)
    bare=work/"git-source";src=work/"source"
    git(["init","--bare",str(bare)])
    git(["remote","add","origin",remote],bare)
    git(["fetch","--depth=1","--filter=blob:none","--no-tags","origin",ref],bare)
    commit=git(["rev-parse","FETCH_HEAD"],bare).decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}",commit) or ref!="HEAD" and commit!=ref:raise ValueError("source revision mismatch")
    args=["ls-tree","-r","-z","--full-tree",commit]
    if scope:args+=["--",scope]
    entries=[entry for entry in git(args,bare).split(b"\0") if entry]
    if not entries or len(entries)>200:raise ValueError("source has zero or >200 files in automatic scope; select an individual plugin or assisted workflow")
    src.mkdir()
    total=0;seen=set()
    for entry in entries:
        meta,raw_path=entry.split(b"\t",1);mode,typ,oid=meta.decode().split()
        if mode not in {"100644","100755"} or typ!="blob":raise ValueError("unsupported link/submodule")
        rel=raw_path.decode("utf-8")
        if scope:
            if not rel.startswith(scope+"/"):raise ValueError("scope is not a directory")
            rel=rel[len(scope)+1:]
        q=safe_tree_path(rel)
        if rel.casefold() in seen:raise ValueError("case conflict")
        seen.add(rel.casefold())
        size=int(git(["cat-file","-s",oid],bare))
        total+=size
        if size>1_000_000 or total>10_000_000:raise ValueError("source exceeds automatic byte budget")
        data=git(["cat-file","blob",oid],bare)
        if len(data)!=size:raise ValueError("source blob size mismatch")
        path=src.joinpath(*q.parts);path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:f.write(data)
    return src,commit,remote,scope

def sha_or_none(p):return adapter.sha(p.read_bytes()) if p.exists() else None
def code_hashes():return {p.name:adapter.sha(p.read_bytes()) for p in (HERE/"workflow.py",HERE/"adapter.py",HERE/"install.py",HERE/"report_data.py",HERE/"render_report.py",HERE/"graphify_evidence.py")}
def make_report(work,name):
    from render_report import render
    target=work/name
    if target.exists():raise ValueError("report already exists")
    render(work,target)
    return str(target)
def pathcheck(project,work):
    install.check(project);project=project.resolve(strict=True)
    install.check(work)
    if project==pathlib.Path.home().resolve() or project==pathlib.Path(project.anchor):raise ValueError("require a project distinct from home/root")
    if not project.is_dir():raise ValueError("project must exist")
    return project,work.resolve()
def prepare(url,project,work,graphify_python=None):
    project,work=pathcheck(project,work)
    if work.exists():raise ValueError("work directory already exists")
    if work==project or project.is_relative_to(work):raise ValueError("work must be separate from project root")
    work.mkdir(parents=True)
    source_graph=None
    try:
        src,commit,remote,scope=snapshot(url,work)
        if graphify_python is not None:
            source_graph=graphify_evidence.capture(src,work/"graphify-source",adapter.inventory(src),graphify_python)
        analysis=adapter.analyze(src)
        _,config,_,receipt=install.paths(project)
        if receipt.exists():raise ValueError("existing installation receipt")
        plan={"release":RELEASE,"repository":remote,"commit":commit,"scope":scope,
          "project":str(project),"work":str(work),"analysis":analysis,"analysis_sha256":adapter.sha(adapter.encoded(analysis)),
          "existing_hooks_sha256":sha_or_none(config),"adapter_code":code_hashes(),
          "permissions":["create candidate and QA evidence in work","merge project .codex/hooks.json and create receipt if approved","review/trust only generated hooks through native Codex UI if approved"],
          "gaps":["automatic static subset only","native delivery must be separately observed; no identical LLM response guarantee"],
          "rollback":"restore original hooks bytes only if unchanged since install"}
        if source_graph is not None:
            # Deterministic preview only: no source execution or project changes.
            preview=work/"graphify-candidate-preview"
            with contextlib.redirect_stdout(io.StringIO()):adapter.build(src,preview,plan["analysis_sha256"])
            preview_files=adapter.inventory(preview)
            generated={p:h for p,h in preview_files.items() if not p.startswith("upstream/")}
            target_graph=graphify_evidence.capture(preview,work/"graphify-target",generated,graphify_python)
            mappings=[{"id":r["id"],"source":r["source"],"target":r["id"]+".py"} for r in analysis["handlers"]]
            comparison=graphify_evidence.compare(source_graph,target_graph,mappings)
            plan["graphify_evidence"]={"source":source_graph,"target":target_graph,"comparison":comparison,"preview_manifest":preview_files}
            plan["permissions"].append("use local Graphify code-only AST on isolated source and generated preview; no remote provider or hook installation")
            plan["gaps"].append("Graphify observations are structural, not functional parity; docs and manifests are separately inventoried.")
        digest=adapter.sha(adapter.encoded(plan))
        (work/"preflight.json").write_bytes(adapter.encoded({"plan":plan,"plan_sha256":digest}))
        report=make_report(work,"report.html")
        print(json.dumps({"status":"AWAITING_APPROVAL","commit":commit,"scope":scope,"plugin":analysis["plugin"],"handler_coverage":analysis["estimated_handler_coverage"],"project":str(project),"permissions":plan["permissions"],"gaps":plan["gaps"],"plan_sha256":digest,"report":report,**({"graphify_evidence":plan["graphify_evidence"]["comparison"]} if "graphify_evidence" in plan else {})},indent=2))
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as e:
        blocked={"status":"BLOCKED","reason":str(e),"action":"Assisted analysis required; no hook applied"}
        if source_graph is not None:blocked["graphify_source"]=source_graph
        (work/"blocked.json").write_bytes(adapter.encoded(blocked))
        if not (work/"preflight.json").exists():make_report(work,"report-blocked.html")
        raise

def load_plan(work,approved):
    install.check(work);work=work.resolve(strict=True)
    p=adapter.read_json(adapter.relative_file(work,"preflight.json"));plan=p["plan"]
    if p["plan_sha256"]!=approved or adapter.sha(adapter.encoded(plan))!=approved or plan["work"]!=str(work) or plan["adapter_code"]!=code_hashes():raise ValueError("approval/source code mismatch")
    project,_=pathcheck(pathlib.Path(plan["project"]),work)
    return work,project,plan

def apply(work,approved):
    work,project,plan=load_plan(work,approved)
    _,config,_,receipt=install.paths(project)
    if sha_or_none(config)!=plan["existing_hooks_sha256"] or receipt.exists():raise ValueError("target changed after approval")
    src=work/"source";candidate=work/"candidate"
    if adapter.analyze(src)!=plan["analysis"]:raise ValueError("source changed after approval")
    evidence=plan.get("graphify_evidence")
    if evidence is not None:
        graphify_evidence.verify(work/"graphify-source",evidence["source"])
        graphify_evidence.verify(work/"graphify-target",evidence["target"])
        if adapter.inventory(src)!=evidence["source"]["input_manifest"]:
            raise ValueError("Graphify source evidence stale")
    adapter.build(src,candidate,plan["analysis_sha256"])
    if evidence is not None and adapter.inventory(candidate)!=evidence["preview_manifest"]:
        raise ValueError("generated candidate differs from Graphify preview")
    # Validate each generated script against the pinned plan, never upstream code.
    results=[]
    for row in plan["analysis"]["handlers"]:
        proc=subprocess.run([sys.executable,"-I","-B",str(candidate/(row["id"]+".py"))],capture_output=True,timeout=10,check=True)
        val=adapter.strict_json(proc.stdout.decode("utf-8"))
        if val!=row["output"]:raise ValueError("generated output parity failure")
        results.append({"id":row["id"],"expected_sha256":adapter.sha(adapter.encoded(row["output"])),"actual_sha256":adapter.sha(adapter.encoded(val)),"status":"PASS"})
    nested,nested_sha,original,new=install.create_plan(candidate,project)
    if nested["original_sha256"]!=plan["existing_hooks_sha256"]:raise ValueError("target changed")
    implementation={"outer_sha256":approved,"install_sha256":nested_sha,"tests":results,"status":"CANDIDATE_QA_PASS_PENDING_NATIVE"}
    if evidence is not None:
        implementation["graphify_candidate_bytes_match"]=True
    (work/"implementation.json").write_bytes(adapter.encoded(implementation))
    proc=subprocess.run([sys.executable,"-I","-B",str(HERE/"install.py"),str(candidate),str(project),"--apply","--approve-sha",nested_sha],capture_output=True,text=True,timeout=10)
    if proc.returncode:raise ValueError("installation blocked; review receipt and logs")
    report=make_report(work,"report-implementation.html")
    print(json.dumps({"status":"INSTALLED_UNTRUSTED_PENDING_NATIVE_QA","tests":results,"candidate":str(candidate),"install_sha256":nested_sha,"outer_sha256":approved,"report":report,"next":"Review only generated hooks via Codex /hooks; verify native lifecycle. No extra model call unless needed."},indent=2))
def rollback(work,approved):
    work,project,plan=load_plan(work,approved)
    impl=adapter.read_json(adapter.relative_file(work,"implementation.json"))
    if impl["outer_sha256"]!=approved:raise ValueError("approval mismatch")
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"install.py"),str(work/"candidate"),str(project),"--rollback","--approve-sha",impl["install_sha256"]],capture_output=True,text=True,timeout=10)
    if p.returncode:raise ValueError("rollback blocked, preserve evidence")
    _,config,_,receipt=install.paths(project)
    if sha_or_none(config)!=plan["existing_hooks_sha256"] or receipt.exists():raise ValueError("rollback not verified")
    (work/"rollback.json").write_bytes(adapter.encoded({"outer_sha256":approved,"original_sha256":sha_or_none(config),"status":"PASS"}))
    make_report(work,"report-rollback.html")
    print("ROLLBACK_PASS")
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("prepare");a.add_argument("url");a.add_argument("project",type=pathlib.Path);a.add_argument("work",type=pathlib.Path);a.add_argument("--graphify-python",type=pathlib.Path,help="opt in to a trusted Graphify 0.9.136 virtual-environment Python")
    for name in ("apply","rollback"):
        a=sub.add_parser(name);a.add_argument("work",type=pathlib.Path);a.add_argument("--approve-sha",required=True)
    x=p.parse_args()
    try:
        if x.action=="prepare":prepare(x.url,x.project,x.work,x.graphify_python)
        elif x.action=="apply":apply(x.work,x.approve_sha)
        else:rollback(x.work,x.approve_sha)
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as e:print("BLOCKED:",str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())
