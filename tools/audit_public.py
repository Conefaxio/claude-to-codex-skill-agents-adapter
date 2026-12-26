"""Conservative release hygiene scan. Only scans this repository distribution."""
import hashlib,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
RULES={
    "private-path":r"(?i)(?:[a-z]:[\\/]Users[\\/][^\\/\s]+[\\/]|/workspace/scratch/[a-z0-9]+|/home/[^/\s]+/\.codex/)",
    "private-library-id":r"\b(?:libfile|Sentinel)_[A-Za-z0-9]{20,}\b",
    "private-key":r"-----BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?PRIVATE KEY-----",
    "token-shape":r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})\b",
}
scanned=0;fail=[]
for p in sorted(ROOT.rglob("*")):
    rel=p.relative_to(ROOT)
    if any(x in {".git","__pycache__",".venv"} for x in rel.parts):continue
    if p.is_symlink():fail.append((str(rel),"symlink"));continue
    if not p.is_file():continue
    if p.name.startswith(".env") or p.suffix in {".pfx",".p12",".key",".pem"}:fail.append((str(rel),"sensitive filename"));continue
    if p.resolve()==pathlib.Path(__file__).resolve():continue
    if rel.as_posix() == "docs/demo-ctc.gif":
        data=p.read_bytes()
        if not data.startswith(b"GIF89a") or data[-1:]!=b";" or hashlib.sha256(data).hexdigest()!="6fe63d213e3652bda4cd0b60a927f56c4277e0597d040d42054555022b7537da":
            fail.append((str(rel),"unreviewed demo GIF bytes"))
        else:scanned+=1
        continue
    if rel.as_posix() in {"claude-to-codex-adapter-cca/assets/adapter-icon.png","claude-to-codex-adapter-cca/assets/adapter-icon-large.png"}:
        data=p.read_bytes()
        # Allow only simple generated static PNGs, no ancillary metadata chunks.
        if not data.startswith(bytes.fromhex("89504e470d0a1a0a")):fail.append((str(rel),"invalid icon format"));continue
        i=8;chunks=[]
        while i+12<=len(data):
            n=int.from_bytes(data[i:i+4],"big");chunks.append(data[i+4:i+8]);i+=12+n
        if i!=len(data) or chunks[-1:]!=[b"IEND"] or set(chunks)-{b"IHDR",b"IDAT",b"IEND",b"PLTE",b"tRNS"}:fail.append((str(rel),"unexpected PNG metadata"))
        scanned+=1;continue
    try:s=p.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError,OSError):fail.append((str(rel),"non-text/unreadable release artifact"));continue
    scanned+=1
    for name,rule in RULES.items():
        if re.search(rule,s):fail.append((str(rel),name))
if fail:
    for path,reason in fail: print("BLOCKED",path,reason)
    sys.exit(1)
print("PUBLIC_HYGIENE_PASS",scanned,"text files; heuristic scan, not proof of absence of all secrets")
