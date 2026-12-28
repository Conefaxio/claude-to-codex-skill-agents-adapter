#!/usr/bin/env python3
"""Optional local-only Graphify evidence. Graph observations are not parity tests."""
from __future__ import annotations
import argparse
import json
import os
import pathlib
import stat
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import adapter

VERSION = "0.9.136"
UPSTREAM = "https://github.com/Graphify-Labs/graphify"
MAX_GRAPH_BYTES = 10_000_000
MAX_FILES = 200
MAX_BYTES = 10_000_000
# Deliberately omit documents, configurations, manifests, binaries and .graphifyrc.
# CCA inventories those independently. Never interpret semantic documents via LLM.
CODE = {".py", ".pyi", ".sh", ".bash", ".ps1", ".js", ".jsx", ".mjs", ".cjs",
        ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".hpp", ".cs",
        ".rb", ".lua", ".php", ".swift", ".kt"}
RUNNER = r'''
import importlib.metadata, runpy, sys
if importlib.metadata.version("graphifyy") != "0.9.136":
    raise SystemExit("unsupported Graphify version")
blocked = []
def guard(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system",
            "os.posix_spawn", "os.fork", "os.forkpty", "os.exec", "os.startfile",
            "os.startfile/2", "os.spawn"):
        blocked.append(event)
        raise PermissionError("CCA local extractor denied a network/process operation")
# On CPython Windows platform.system() otherwise calls socket.gethostname()
# through platform.uname(). Report the known OS without querying host identity.
if sys.platform == "win32":
    import platform
    platform.system = lambda: "Windows"
sys.addaudithook(guard)
sys.argv = ["graphify", *sys.argv[1:]]
try:
    runpy.run_module("graphify", run_name="__main__")
finally:
    if blocked:
        raise SystemExit("CCA blocked network/process operation")
'''

def inspect_path(path):
    info = path.lstat()
    if path.is_symlink() or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError("Graphify evidence refuses links/reparse points")

def safe_rel(path):
    if not isinstance(path, str) or not path or "\\" in path or ":" in path:
        raise ValueError("invalid graph evidence path")
    p = pathlib.PurePosixPath(path)
    if p.is_absolute() or p.as_posix() != path or any(x in {".", "..", ".git"} for x in p.parts):
        raise ValueError("invalid graph evidence path")
    return p

def component_inventory(files):
    rows = []
    for rel in sorted(files):
        p = safe_rel(rel)
        parts = set(p.parts)
        kind = None
        if p.name == "SKILL.md" or "skills" in parts: kind = "skill"
        elif "agents" in parts: kind = "agent"
        elif "commands" in parts: kind = "command"
        elif "hooks" in parts or "hooks-handlers" in parts or p.name == "hooks.json": kind = "hook"
        elif p.name == ".mcp.json": kind = "MCP configuration"
        elif p.name in {"plugin.json", "marketplace.json", "settings.json", "settings.local.json"}: kind = "plugin/settings"
        elif p.name in {"package.json", "requirements.txt", "pyproject.toml"}: kind = "dependency manifest"
        elif p.name in {"CLAUDE.md", "AGENTS.md"}: kind = "instructions"
        if kind: rows.append({"path": rel, "kind": kind, "sha256": files[rel]})
    return rows

def corpus_inventory(root, files):
    """Return only explicitly allowed code; verify every input hash and bound size."""
    if not files or len(files) > MAX_FILES:
        raise ValueError("Graphify source file-count budget exceeded")
    total = 0
    corpus = {}
    for rel, digest in files.items():
        p = safe_rel(rel)
        source = adapter.relative_file(root, rel)
        for parent in [source, *source.parents]:
            if parent == root: break
            inspect_path(parent)
        total += source.stat().st_size
        if total > MAX_BYTES: raise ValueError("Graphify source byte budget exceeded")
        if adapter.sha(source.read_bytes()) != digest: raise ValueError("Graphify source changed")
        if p.suffix.lower() in CODE and not any(x.startswith(".") and x not in {".claude",".claude-plugin",".agents",".codex"} for x in p.parts):
            corpus[rel] = digest
    if not corpus: raise ValueError("Graphify has no allowed source code; use the static inventory instead")
    return corpus

def local_env(home):
    # No inherited API keys, providers, proxy settings, PYTHONPATH or Git overrides.
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "SystemRoot", "WINDIR", "COMSPEC", "PATHEXT") if k in os.environ}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home), LOCALAPPDATA=str(home),
               XDG_CONFIG_HOME=str(home), XDG_CACHE_HOME=str(home), XDG_DATA_HOME=str(home),
               TEMP=str(home), TMP=str(home), TMPDIR=str(home), PATH=os.defpath,
               GRAPHIFY_BACKEND="none", PYTHONHASHSEED="0")
    return env

def summarize(raw, corpus):
    """Strictly scope real raw Graphify AST observations; retain only metadata."""
    if not isinstance(raw, dict) or raw.get("input_tokens") != 0 or raw.get("output_tokens") != 0:
        raise ValueError("Graphify did not report a zero-token extraction")
    nodes, edges = raw.get("nodes"), raw.get("edges")
    if not isinstance(nodes, list) or not nodes or not isinstance(edges, list):
        raise ValueError("missing Graphify nodes/edges")
    if raw.get("hyperedges", []) != []:
        raise ValueError("unexpected Graphify hyperedges in code-only extraction")
    ids = {}
    observed = set()
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str) or not node["id"] or node["id"] in ids:
            raise ValueError("invalid or duplicate Graphify node ID")
        file = node.get("source_file", "")
        if file in corpus:
            observed.add(file)
        elif not (node.get("external") is True or node.get("type") == "external"):
            raise ValueError("Graphify node lacks in-scope provenance")
        elif file:
            safe_rel(file)  # external import labels must not be absolute/traversal paths
        ids[node["id"]] = file if file in corpus else None
    counts = {"EXTRACTED": 0, "INFERRED": 0, "AMBIGUOUS": 0, "OTHER": 0}
    dependencies = set()
    for e in edges:
        if not isinstance(e, dict) or e.get("source") not in ids or e.get("target") not in ids:
            raise ValueError("Graphify edge endpoint missing")
        source = e.get("source_file")
        relation = e.get("relation")
        if source not in corpus or not isinstance(relation, str) or not relation:
            raise ValueError("Graphify edge lacks in-scope provenance")
        confidence = e.get("confidence")
        counts[confidence if confidence in counts else "OTHER"] += 1
        left, right = ids[e["source"]], ids[e["target"]]
        if left and right and left != right:
            dependencies.add((left, right, relation, str(confidence), source))
    return {"nodes": len(nodes), "edges": len(edges), "edge_confidence": counts,
            "observed_files": sorted(observed), "unobserved_code_files": sorted(set(corpus)-observed),
            "cross_file_edges": [{"from": l, "to": r, "relation": rel, "confidence": c, "source_file": s}
                                 for l,r,rel,c,s in sorted(dependencies)], "input_tokens": 0, "output_tokens": 0}

def read_raw(path):
    if path.stat().st_size > MAX_GRAPH_BYTES: raise ValueError("Graphify output exceeds size budget")
    data = path.read_bytes()
    return adapter.strict_json(data.decode("utf-8")), adapter.sha(data)

def capture(root, dest, files, python):
    inspect_path(root)
    root = root.resolve(strict=True)
    dest = dest.absolute()
    for parent in dest.parents:
        if parent.exists(): inspect_path(parent)
    dest=dest.resolve()
    if dest.exists() or dest.is_relative_to(root): raise ValueError("use a fresh Graphify directory outside source")
    # Preserve the venv shim path (resolving it would bypass the venv on POSIX).
    python = pathlib.Path(python)
    if not python.is_absolute() or not python.is_file() or python.resolve().is_relative_to(root):
        raise ValueError("supply an absolute trusted Graphify virtual-environment Python outside the corpus")
    corpus = corpus_inventory(root, files)
    dest.mkdir(parents=True)
    isolated = dest/"corpus"
    isolated.mkdir()
    home = dest/"home"; home.mkdir()
    output = dest/"output"; output.mkdir()
    for rel, digest in corpus.items():
        source = adapter.relative_file(root, rel)
        data = source.read_bytes()
        if adapter.sha(data) != digest: raise ValueError("Graphify source changed")
        target = isolated.joinpath(*safe_rel(rel).parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f: f.write(data)
    args = [str(python), "-I", "-B", "-c", RUNNER, "extract", str(isolated),
            "--code-only", "--no-cluster", "--no-gitignore", "--max-workers=1", "--out", str(output)]
    proc = subprocess.run(args, cwd=dest, env=local_env(home), capture_output=True, timeout=120)
    if proc.returncode: raise ValueError("Graphify local extraction failed or unsupported version; no graph claim")
    raw_path = adapter.relative_file(dest.resolve(), "output/graphify-out/graph.json")
    raw, digest = read_raw(raw_path)
    # Verify that the isolated byte set was not changed by the extractor.
    if adapter.inventory(isolated) != corpus or corpus_inventory(root, files) != corpus:
        raise ValueError("Graphify corpus changed during extraction")
    summary = {"engine": "Graphify", "version": VERSION, "upstream": UPSTREAM,
               "mode": "code-only AST; no LLM, no clustering", "graph_sha256": digest,
               "input_manifest": files, "corpus_manifest": corpus,
               "not_submitted_to_graphify": sorted(set(files)-set(corpus)),
               "components": component_inventory(files), **summarize(raw, corpus)}
    (dest/"summary.json").write_bytes(adapter.encoded(summary))
    return summary

def verify(dest, expected):
    inspect_path(dest)
    dest = dest.resolve(strict=True)
    actual = adapter.read_json(adapter.relative_file(dest, "summary.json"))
    if actual != expected: raise ValueError("Graphify summary changed after approval")
    raw, digest = read_raw(adapter.relative_file(dest, "output/graphify-out/graph.json"))
    if digest != expected["graph_sha256"]: raise ValueError("Graphify graph changed after approval")
    for key, val in summarize(raw, expected["corpus_manifest"]).items():
        if actual.get(key) != val: raise ValueError("Graphify observations changed after approval")
    inspect_path(dest/"corpus")
    if adapter.inventory(dest/"corpus") != expected["corpus_manifest"]:
        raise ValueError("Graphify evidence corpus changed after approval")

def compare(source, target, mappings):
    """Only explicit source-to-target mappings. No graph-size parity inference."""
    if not isinstance(mappings,list) or not mappings or len(mappings)>MAX_FILES:
        raise ValueError("supply one or more explicit mappings")
    rows = []
    ids=set()
    for mapping in mappings:
        if not isinstance(mapping,dict) or set(mapping)!={"id","source","target"} or not all(isinstance(v,str) and v for v in mapping.values()) or mapping["id"] in ids:
            raise ValueError("invalid or duplicate Graphify mapping")
        ids.add(mapping["id"])
        left, right = mapping["source"], mapping["target"]
        if left not in source["input_manifest"] or right not in target["input_manifest"]:
            raise ValueError("Graphify mapping references an unpinned file")
        status = "OBSERVED_BOTH" if left in source["observed_files"] and right in target["observed_files"] else "UNOBSERVED"
        rows.append({**mapping, "source_sha256": source["input_manifest"][left],
                     "target_sha256": target["input_manifest"][right], "status": status})
    target_edges={(e["from"],e["to"],e["relation"]) for e in target["cross_file_edges"]}
    by_source={}
    for row in rows:by_source.setdefault(row["source"],set()).add(row["target"])
    relations=[]
    for edge in source["cross_file_edges"]:
        pairs=[(l,r,edge["relation"]) for l in by_source.get(edge["from"],()) for r in by_source.get(edge["to"],())]
        relations.append({**edge,"status":"OBSERVED_TARGET" if any(p in target_edges for p in pairs) else ("NOT_OBSERVED_TARGET" if pairs else "UNMAPPED_ENDPOINT")})
    return {"mappings": rows,"source_cross_file_relations":relations, "mapped_source_files": sorted({r["source"] for r in rows}),
            "unmapped_source_components": [r for r in source["components"] if r["path"] not in {m["source"] for m in rows}],
            "unmapped_source_code": sorted(set(source["corpus_manifest"])-{r["source"] for r in rows}),
            "unmapped_target_code": sorted(set(target["corpus_manifest"])-{r["target"] for r in rows}),
            "warning": "Graph evidence is structural only, never proof of functional equivalence."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("inspect","compare"):
        c=sub.add_parser(name)
        c.add_argument("source",type=pathlib.Path)
        if name=="compare":
            c.add_argument("target",type=pathlib.Path)
            c.add_argument("mapping",type=pathlib.Path,help="JSON list of {id, source, target} relative file mappings")
        c.add_argument("output",type=pathlib.Path)
        c.add_argument("--graphify-python",required=True,type=pathlib.Path)
    a=p.parse_args()
    try:
        inspect_path(a.source)
        root=a.source.resolve(strict=True)
        if a.command=="inspect":
            result=capture(root,a.output,adapter.inventory(root),a.graphify_python)
        else:
            inspect_path(a.target)
            target=a.target.resolve(strict=True)
            output=a.output.resolve()
            if output.exists() or output.is_relative_to(root) or output.is_relative_to(target) or root.is_relative_to(output) or target.is_relative_to(output):
                raise ValueError("use a fresh output directory outside both source and target")
            output.mkdir(parents=True)
            source_graph=capture(root,output/"source",adapter.inventory(root),a.graphify_python)
            target_graph=capture(target,output/"target",adapter.inventory(target),a.graphify_python)
            result={"source":source_graph,"target":target_graph,"comparison":compare(source_graph,target_graph,adapter.read_json(a.mapping))}
            (output/"comparison.json").write_bytes(adapter.encoded(result))
        print(json.dumps(result,indent=2,ensure_ascii=True))
        return 0
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("GRAPHIFY_EVIDENCE_BLOCKED:",str(e),file=sys.stderr)
        return 2

if __name__=="__main__": sys.exit(main())
