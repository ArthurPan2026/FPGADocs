"""Extract selected routed Vivado report rows. No Vivado installation required."""
import argparse, re, json
from pathlib import Path
from . import digest

def extract(path):
    data=path.read_bytes()
    body=data.decode("utf8").replace("\r\n","\n")
    item={"sha256":digest(data)}
    for field in ("Design","Device","Design State","Tool Version"):
        hit=re.search(r"(?m)^\|\s*"+field+r"\s*:\s*(.+)$",body)
        if hit:
            item[field]=hit[1].strip()
    timing=re.search(r"(?m)^\s*WNS\(ns\).*WPWS\(ns\).*\n[ -]+\n([ \d.\-]+)$",body)
    if timing:
        row=timing[1].split()
        if len(row)!=12:
            raise ValueError("Unrecognized timing columns")
        item.update(wns=float(row[0]),whs=float(row[4]),wpws=float(row[8]),fail=int(row[10]),row=timing[1].strip())
    else:
        for label,key in [("Slice LUTs","lut"),("Slice Registers","ff"),("Block RAM Tile","bram"),("DSPs","dsp")]:
            line=re.search(r"(?m)^\|\s*"+label+r"\s*\|.*$",body)
            if not line:
                raise ValueError(label)
            fields=[x.strip() for x in line[0].split("|")]
            item[key]=dict(used=fields[2],available=fields[5],percent=fields[6],row=line[0])
    return item

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--release",type=Path,required=True)
    a=p.parse_args()
    facts={"release":json.loads(a.release.read_text(encoding="utf8"))["release"]}
    reports={f.stem:extract(f) for f in a.directory.glob("*.rpt")}
    if not reports or len({r.get("Design") for r in reports.values()})!=1:
        raise ValueError("Missing or mixed designs")
    for k in ["wns","whs"]:
        if facts["release"][k+"_ns"]!=reports["timing_summary"][k]:
            raise ValueError("Release mismatch: "+k)
    facts.update(reports)
    a.output.write_text(json.dumps(facts,indent=2,sort_keys=True)+"\n",encoding="utf8")
