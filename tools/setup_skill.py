#!/usr/bin/env python3
"""Install only this skill into a project, with a fixed plan and safe removal."""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, stat, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAME="claude-to-codex-adapter-cca"
VERSION=(ROOT/"VERSION").read_text(encoding="utf-8").strip()
FILES=("SKILL.md","references/contract.md","references/roles.md",
       "scripts/adapter.py","scripts/install.py","scripts/inventory.py","scripts/workflow.py","scripts/graphify_evidence.py",
       "scripts/report_data.py","scripts/render_report.py","scripts/instruction_budget.py","agents/openai.yaml","assets/adapter-icon.png","assets/adapter-icon-large.png","assets/adapter-logo.svg","assets/report-template.html")
RECEIPT=".adapter-skill-receipt.json"
def encode(v):return (json.dumps(v,sort_keys=True,ensure_ascii=True,indent=2)+"\n").encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def inspect(p):
    if p.is_symlink():raise ValueError("symlink refused")
    try: info=p.lstat()
    except FileNotFoundError:return
    if getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0):raise ValueError("reparse point refused")
def target(project, user_scope=False):
    inspect(project);project=project.resolve(strict=True)
    if not project.is_dir() or (project==pathlib.Path.home().resolve() and not user_scope) or project==pathlib.Path(project.anchor):raise ValueError("require separate project scope")
    for p in (project/".agents",project/".agents/skills",project/".agents/skills"/NAME):inspect(p)
    return project/".agents/skills"/NAME
def plan(dest):
    if dest.exists():raise ValueError("existing skill; refuse overwrite")
    data={}
    for rel in FILES:
        p=ROOT/NAME/rel;inspect(p)
        if not p.is_file():raise ValueError("missing release file")
        data[rel]=digest(p.read_bytes())
    doc={"version":VERSION,"target":str(dest),"files":data,"permissions":["create skill at exact target path only"],"activation":"no hooks or agents are installed or trusted"}
    return doc,digest(encode(doc))
def uninstall(dest,approved):
    receipt=dest/RECEIPT;inspect(receipt)
    rec=json.loads(receipt.read_text())
    doc=rec["plan"]
    if approved!=rec["plan_sha256"] or digest(encode(doc))!=approved or doc.get("target")!=str(dest) or set(doc.get("files",{}))!=set(FILES):raise ValueError("uninstall SHA mismatch")
    seen=set();dirs=set()
    for p in dest.rglob("*"):
        inspect(p)
        if p.is_file():seen.add(p.relative_to(dest).as_posix())
        elif p.is_dir():dirs.add(p.relative_to(dest).as_posix())
    if dirs!={str(pathlib.PurePosixPath(rel).parent) for rel in FILES if "/" in rel}:raise ValueError("uninstall conflict: unexpected directories")
    if seen!=set(FILES)|{RECEIPT}:raise ValueError("uninstall conflict: extra or missing files")
    for rel,want in doc["files"].items():
        if digest((dest/rel).read_bytes())!=want:raise ValueError("uninstall conflict: changed file "+rel)
    # Never remove recursively. Delete known verified files only; leave parent dirs.
    for rel in FILES:(dest/rel).unlink()
    receipt.unlink()
    for sub in sorted({str(pathlib.PurePosixPath(rel).parent) for rel in FILES if "/" in rel},reverse=True):
        (dest/sub).rmdir()
    dest.rmdir()
    print("SKILL_UNINSTALLED")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("project",type=pathlib.Path,nargs="?");ap.add_argument("--user",action="store_true",help="install once under current user home")
    g=ap.add_mutually_exclusive_group();g.add_argument("--apply",action="store_true");g.add_argument("--uninstall",action="store_true")
    ap.add_argument("--approve-sha");ap.add_argument("--interactive",action="store_true",help="show plan and confirm this operation once");a=ap.parse_args()
    try:
        if a.user == (a.project is not None):raise ValueError("choose exactly one: --user or project")
        project=pathlib.Path.home() if a.user else a.project
        dest=target(project,a.user)
        if a.interactive and a.approve_sha:raise ValueError("use interactive or explicit SHA, not both")
        if a.uninstall:
            approved=a.approve_sha
            if a.interactive:
                inspect(dest/RECEIPT)
                rec=json.loads((dest/RECEIPT).read_text(encoding="utf-8"))
                print(json.dumps(rec,indent=2))
                if input("Remove this exact skill? [y/N] ").strip().lower() not in {"y","yes","si","sí"}:
                    print("DECLINED");return 0
                approved=rec["plan_sha256"]
            uninstall(dest,approved);return 0
        doc,sha=plan(dest)
        if a.interactive:
            print(json.dumps({"plan":doc,"plan_sha256":sha},indent=2))
            if input("Install this exact skill? [y/N] ").strip().lower() not in {"y","yes","si","sí"}:
                print("DECLINED");return 0
            a.approve_sha=sha
            if plan(dest)[1]!=sha:raise ValueError("plan changed")
        elif not a.apply:
            print(json.dumps({"plan":doc,"plan_sha256":sha},indent=2));return 0
        if a.approve_sha!=sha:raise ValueError("plan SHA mismatch")
        dest.parent.mkdir(parents=True,exist_ok=True);target(project,a.user)
        dest.mkdir()
        # Receipt created before files; preserves incomplete install for manual reconciliation.
        with (dest/RECEIPT).open("xb") as f:f.write(encode({"plan":doc,"plan_sha256":sha}))
        for rel,want in doc["files"].items():
            data=(ROOT/NAME/rel).read_bytes()
            if digest(data)!=want:raise ValueError("source changed")
            p=dest/rel;p.parent.mkdir(exist_ok=True)
            with p.open("xb") as f:f.write(data)
        print("SKILL_INSTALLED_NO_HOOKS",sha);return 0
    except (OSError,ValueError,KeyError,TypeError,EOFError) as e:
        print("BLOCKED:",str(e),file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
