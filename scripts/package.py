#!/usr/bin/env python3
import hashlib, os, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
INCLUDE=(".workbench","cases","docs","policy","schemas","scripts","src","tests","templates")
FILES=("README.md","pyproject.toml","examples/issue-triage.workflow.json")
EXCLUDE={"__pycache__","evidence","examples","release",".inspect-case"}

def payload():
    out=[]
    for top in INCLUDE:
        for p in (ROOT/top).rglob("*"):
            if p.is_file() and not any(x in EXCLUDE for x in p.relative_to(ROOT).parts) and p.suffix!=".pyc":out.append(p)
    out += [ROOT/x for x in FILES]
    return sorted(set(out),key=lambda p:p.relative_to(ROOT).as_posix())

def build():
    release=ROOT/"release";release.mkdir(exist_ok=True);target=release/"canonrig-0.3.0.zip"
    with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in payload():
            name=p.relative_to(ROOT).as_posix();info=zipfile.ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    digest=hashlib.sha256(target.read_bytes()).hexdigest();(release/"SHA256SUMS.txt").write_text(f"{digest}  {target.name}\n",encoding="ascii",newline="\n");print(digest);return target
if __name__=="__main__":build()
