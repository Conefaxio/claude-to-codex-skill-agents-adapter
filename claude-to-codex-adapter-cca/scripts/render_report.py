#!/usr/bin/env python3
"""Generate a self-contained, non-executing English HTML report."""
from __future__ import annotations
import argparse,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from report_data import load_report
def render(work,output,demo=False):
    data=load_report(work,demo)
    assets=pathlib.Path(__file__).resolve().parent.parent/"assets"
    template=(assets/"report-template.html").read_text(encoding="utf-8")
    logo=(assets/"adapter-logo.svg").read_text(encoding="utf-8")
    encoded=json.dumps(data,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    if output.is_symlink():raise ValueError("report target symlink refused")
    text=template.replace("__LOGO__",logo).replace("__REPORT_JSON__",encoded)
    output.write_text(text,encoding="utf-8",newline="\n")
    return data
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("work",type=pathlib.Path);p.add_argument("--output",type=pathlib.Path);p.add_argument("--public-demo",action="store_true");a=p.parse_args()
    try:
        output=a.output or (a.work/"report.html")
        if output.exists():raise ValueError("choose a new output path; previous report preserved")
        d=render(a.work,output,a.public_demo);print("REPORT_READY",d["status"],output)
    except (ValueError,TypeError,KeyError,OSError) as e:print("REPORT_BLOCKED",str(e),file=sys.stderr);sys.exit(2)
