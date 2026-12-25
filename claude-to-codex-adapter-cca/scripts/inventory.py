#!/usr/bin/env python3
"""Read-only static inventory; no repository execution, symlink traversal or secrets."""
import argparse, hashlib, json, os, pathlib, re, subprocess
P=argparse.ArgumentParser(); P.add_argument('checkout'); P.add_argument('--scope',default='.'); a=P.parse_args()
base=pathlib.Path(a.checkout).resolve(strict=True); root=(base/a.scope).resolve(strict=True)
if not root.is_relative_to(base): raise SystemExit('scope outside checkout')
rows=[]; keys={'hooks.json','settings.json','plugin.json','SKILL.md','CLAUDE.md','AGENTS.md','.mcp.json','package.json','pyproject.toml','requirements.txt','LICENSE','NOTICE'}
for folder, dirs, files in os.walk(root,followlinks=False):
 dirs[:]=sorted(d for d in dirs if d not in {'.git','node_modules','.venv','__pycache__'} and not (pathlib.Path(folder)/d).is_symlink())
 for name in sorted(files):
  p=pathlib.Path(folder)/name; rel=p.relative_to(root).as_posix()
  if p.is_symlink() or name.startswith('.env') or p.stat().st_size>5_000_000: continue
  raw=p.read_bytes(); item={'path':rel,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':'file'}
  if name in keys or any(x in p.parts for x in ('agents','hooks','skills','commands')):
   item['kind']='component'; s=raw.decode('utf-8','replace'); item['function_hook_events']=sorted(set(re.findall(r'\bon\(["\']([\w.]+)["\']',s))); item['claude_apis']=sorted(set(re.findall(r'\$\.([\w.]+)\(',s)))
  rows.append(item)
try: commit=subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
except subprocess.CalledProcessError: commit=None
print(json.dumps({'scope':a.scope,'commit':commit,'files':rows,'warning':'Static inventory is not proof of compatibility; source may contain further dependencies.'},indent=2))
