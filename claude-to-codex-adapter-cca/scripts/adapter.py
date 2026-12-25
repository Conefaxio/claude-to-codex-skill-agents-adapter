#!/usr/bin/env python3
"""Static, fail-closed adapter for literal-context Claude Code hook plugins.

This module never executes upstream code. It recognizes a conservative subset:
a Bash script writing a quoted, literal heredoc, with optional exit 0.
Unsupported behaviors require a separately reviewed adapter, not a guessed port.
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib, re, shlex, sys

VERSION = "0.1.0-alpha.1"
EVENTS = {"SessionStart", "UserPromptSubmit"}
META = {"name", "version", "description", "author", "repository", "license", "keywords", "category", "homepage"}
DOC_FILES = {"README.md", "LICENSE", "LICENSE.txt", "NOTICE", "NOTICE.txt", ".gitignore"}
def sha(b:bytes)->str: return hashlib.sha256(b).hexdigest()
def encoded(obj)->bytes: return (json.dumps(obj, sort_keys=True, ensure_ascii=True, indent=2)+"\n").encode()
def strict_json(text):
    def unique(pairs):
        result={}
        for key,val in pairs:
            if key in result: raise ValueError("duplicate JSON key: "+key)
            result[key]=val
        return result
    def invalid_constant(value): raise ValueError("invalid JSON constant "+value)
    return json.loads(text,object_pairs_hook=unique,parse_constant=invalid_constant)
def read_json(p): return strict_json(p.read_text(encoding="utf-8"))
def relative_file(root, rel):
    q=pathlib.PurePosixPath(rel)
    if q.is_absolute() or ".." in q.parts or "\\" in rel or not q.parts:
        raise ValueError("unsafe relative path")
    p=root.joinpath(*q.parts)
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
        raise ValueError("missing or unsafe input "+rel)
    for parent in p.parents:
        if parent==root: break
        if parent.is_symlink(): raise ValueError("symlinked input parent")
    return p
def inventory(root):
    out={}
    for p in sorted(root.rglob("*")):
        rel=p.relative_to(root)
        if ".git" in rel.parts: continue
        if p.is_symlink(): raise ValueError("symlink present: "+rel.as_posix())
        if p.is_file():
            if p.name.startswith(".env") or p.suffix.lower() in {".pem",".pfx",".key",".p12"}:raise ValueError("sensitive/unclassified file: "+rel.as_posix())
            if p.stat().st_size>1_000_000: raise ValueError("large/unclassified file")
            out[rel.as_posix()]=sha(p.read_bytes())
    return out
def literal_script(text:str)->str:
    lines=text.splitlines()
    # Whitespace and full-line shell comments allowed only out of the literal.
    i=0
    while i<len(lines) and (not lines[i].strip() or lines[i].lstrip().startswith("#")): i+=1
    if i==len(lines): raise ValueError("no literal output")
    match=re.fullmatch(r"\s*cat\s*<<\s*(['\"])([A-Za-z_][A-Za-z0-9_]*)\1\s*",lines[i])
    if not match: raise ValueError("script not in static quoted-heredoc subset")
    end=match.group(2); i+=1
    start=i
    while i<len(lines) and lines[i]!=end: i+=1
    if i==len(lines): raise ValueError("unterminated literal")
    payload="\n".join(lines[start:i])+"\n"
    trailing=[x.strip() for x in lines[i+1:] if x.strip() and not x.lstrip().startswith("#")]
    if trailing not in ([],["exit 0"]): raise ValueError("script contains additional operations")
    return payload
def project_output(raw,event):
    try: val=strict_json(raw)
    except json.JSONDecodeError as exc: raise ValueError("expected JSON") from exc
    if not isinstance(val,dict) or set(val)-{"continue","hookSpecificOutput"} or val.get("continue",True) is not True:
        raise ValueError("unsupported output or decision")
    specific=val.get("hookSpecificOutput")
    if not isinstance(specific,dict) or set(specific)!={"hookEventName","additionalContext"}:
        raise ValueError("unsupported hook-specific fields")
    if specific["hookEventName"]!=event or not isinstance(specific["additionalContext"],str) or not specific["additionalContext"]:
        raise ValueError("invalid event/context")
    return val
def analyze(root):
    root=root.resolve(strict=True); files=inventory(root)
    plugin=read_json(relative_file(root,".claude-plugin/plugin.json"))
    if not isinstance(plugin,dict) or set(plugin)-META: raise ValueError("unsupported plugin manifest capability")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}",plugin.get("name","")): raise ValueError("invalid plugin name")
    if not any(x in files for x in ("LICENSE","LICENSE.txt")): raise ValueError("license missing")
    config=read_json(relative_file(root,"hooks/hooks.json"))
    if not isinstance(config,dict) or set(config)-{"description","hooks"}: raise ValueError("unsupported hook config")
    groups=config.get("hooks")
    if not isinstance(groups,dict) or not groups: raise ValueError("missing hooks")
    rows=[]; covered={".claude-plugin/plugin.json","hooks/hooks.json"}
    for event, entries in groups.items():
        if event not in EVENTS or not isinstance(entries,list) or not entries: raise ValueError("unsupported event "+str(event))
        for group in entries:
            if not isinstance(group,dict) or set(group)-{"matcher","hooks"} or not isinstance(group.get("hooks"),list) or not group["hooks"]: raise ValueError("unsupported hook group")
            matcher=group.get("matcher")
            if matcher is not None:
                # Only exact known event values, avoiding regex-translation uncertainty.
                if event!="SessionStart" or not isinstance(matcher,str) or any(t not in {"startup","resume","clear","compact"} for t in matcher.split("|")):
                    raise ValueError("unsupported matcher")
            for h in group["hooks"]:
                if not isinstance(h,dict) or set(h)-{"type","command","timeout","statusMessage"} or h.get("type")!="command": raise ValueError("unsupported handler type/config")
                args=shlex.split(h["command"],posix=True)
                if len(args)!=2 or args[0]!="bash" or not args[1].startswith("${CLAUDE_PLUGIN_ROOT}/"): raise ValueError("unsupported command")
                rel=args[1].removeprefix("${CLAUDE_PLUGIN_ROOT}/")
                path=relative_file(root,rel); covered.add(rel)
                if path.suffix!=".sh": raise ValueError("unsupported script type")
                raw=literal_script(path.read_text(encoding="utf-8"))
                output=project_output(raw,event)
                timeout=h.get("timeout",10)
                if type(timeout) is not int or not 1<=timeout<=600: raise ValueError("unsupported timeout")
                status=h.get("statusMessage","Claude adapter: "+plugin["name"])
                if not isinstance(status,str): raise ValueError("invalid status")
                rows.append({"id":f"H{len(rows)+1:03d}","event":event,"matcher":matcher,
                             "source":rel,"source_sha256":files[rel],"output":output,
                             "timeout":timeout,"statusMessage":status})
    if set(files)-covered-DOC_FILES:
        raise ValueError("unclassified files: "+", ".join(sorted(set(files)-covered-DOC_FILES)))
    contract={"adapter":VERSION,"plugin":{"name":plugin["name"],"version":plugin.get("version","unversioned")},
              "source_files":files,"handlers":rows,"estimated_handler_coverage":{"supported":len(rows),"total":len(rows)},
              "guarantee":"static handler translation only; actual session behavior requires native qualification",
              "permissions":["write new migration candidate only","separate approval before project hook installation and trust"],
              "gaps":["model compliance and full cross-platform lifecycle not proven by static translation"]}
    return contract
def build(root, dest, approved):
    plan=analyze(root)
    if sha(encoded(plan))!=approved: raise ValueError("plan SHA mismatch")
    if dest.exists(): raise ValueError("destination exists")
    if dest.resolve().is_relative_to(root.resolve()): raise ValueError("destination must be outside source")
    dest.mkdir(parents=True)
    # No script execution. Retain provenance/license. The generated hook reads
    # only its adjacent sealed JSON; output identity is literal.
    (dest/"plan.json").write_bytes(encoded(plan))
    (dest/"upstream").mkdir()
    for rel, digest in plan["source_files"].items():
        original=relative_file(root.resolve(),rel).read_bytes()
        if sha(original)!=digest: raise ValueError("source changed")
        target=dest/"upstream"/rel; target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(original)
    config={"hooks":{}}
    for row in plan["handlers"]:
        name=row["id"]+".json"; payload=encoded(row["output"])
        (dest/name).write_bytes(payload)
        # Code generation is deterministic: JSON bytes embedded as a Python literal.
        code=("# Generated by "+VERSION+"; derived from "+row["source"]+"; see upstream/LICENSE.\n"
              "import sys\nsys.stdout.buffer.write("+repr(payload)+")\n")
        (dest/(row["id"]+".py")).write_text(code,encoding="utf-8",newline="\n")
        group={"hooks":[{"type":"command","script":row["id"]+".py","timeout":row["timeout"],"statusMessage":row["statusMessage"]}]}
        if row["matcher"] is not None: group["matcher"]=row["matcher"]
        elif row["event"]=="SessionStart": group["matcher"]="startup|resume|clear|compact"
        config["hooks"].setdefault(row["event"],[]).append(group)
    (dest/"hook-template.json").write_bytes(encoded(config))
    (dest/"MANIFEST.json").write_bytes(encoded({p.relative_to(dest).as_posix():sha(p.read_bytes()) for p in sorted(dest.rglob("*")) if p.is_file()}))
    print("BUILT",len(plan["handlers"]), "handlers; no hooks installed")
def main():
    ap=argparse.ArgumentParser(prog="codex-adapter")
    ap.add_argument("--version",action="version",version=VERSION)
    sub=ap.add_subparsers(dest="action",required=True)
    a=sub.add_parser("analyze");a.add_argument("source",type=pathlib.Path)
    b=sub.add_parser("build");b.add_argument("source",type=pathlib.Path);b.add_argument("destination",type=pathlib.Path);b.add_argument("--approve-sha",required=True)
    args=ap.parse_args()
    try:
        if args.action=="analyze":
            plan=analyze(args.source)
            print(json.dumps({"plan":plan,"plan_sha256":sha(encoded(plan))},indent=2,ensure_ascii=True))
        else: build(args.source,args.destination,args.approve_sha)
    except (ValueError, TypeError, KeyError, OSError) as e:
        print("BLOCKED:",str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())
